from __future__ import annotations

import logging
from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from seo.audit_engine import execute_seo_audit
from seo.cwv_service import measure_page_speed_insights
from seo.gsc_service import sync_search_console_data
from seo.metadata_builder import normalize_base_url
from seo.models import SeoScanRun, SeoSettings

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def run_seo_audit_task(self, scan_run_id: int, crawl_mode: str = "auto") -> dict:
    """Execute a queued SeoScanRun in the background with retries and error logging."""
    try:
        scan_run = SeoScanRun.objects.get(pk=scan_run_id)
        if scan_run.status == SeoScanRun.Status.COMPLETED:
            return {"status": "already_completed", "scan_run_id": scan_run_id}
        execute_seo_audit(scan_run=scan_run, crawl_mode=crawl_mode)
        return {
            "status": scan_run.status,
            "scan_run_id": scan_run.pk,
            "pages_scanned": scan_run.pages_scanned,
            "issues_found": scan_run.issues_found,
            "score": scan_run.score,
        }
    except SeoScanRun.DoesNotExist:
        return {"status": "missing", "scan_run_id": scan_run_id}
    except Exception as exc:
        logger.exception("SEO audit background task failed for scan_run_id=%s", scan_run_id)
        if self.request.retries >= self.max_retries:
            SeoScanRun.objects.filter(pk=scan_run_id).update(
                status=SeoScanRun.Status.FAILED,
                finished_at=timezone.now(),
                error_message=str(exc)[:1000],
            )
            return {"status": "failed", "scan_run_id": scan_run_id, "error": str(exc)}
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


@shared_task
def run_scheduled_seo_audit() -> dict:
    """Periodic beat task that respects SeoSettings.auto_audit_frequency (daily/weekly/monthly)."""
    cfg = SeoSettings.get_solo()
    freq = cfg.auto_audit_frequency
    if freq == SeoSettings.AuditFrequency.DISABLED:
        return {"status": "skipped", "reason": "disabled"}

    now = timezone.now()
    last_scheduled = (
        SeoScanRun.objects.filter(
            trigger_type__in=[
                SeoScanRun.TriggerType.SCHEDULED_DAILY,
                SeoScanRun.TriggerType.SCHEDULED_WEEKLY,
                SeoScanRun.TriggerType.SCHEDULED_MONTHLY,
            ],
            status__in=[SeoScanRun.Status.COMPLETED, SeoScanRun.Status.RUNNING, SeoScanRun.Status.QUEUED],
        )
        .order_by("-started_at")
        .first()
    )

    if last_scheduled:
        min_gap = {
            SeoScanRun.AuditFrequency.DAILY: timedelta(hours=20),
            SeoScanRun.AuditFrequency.WEEKLY: timedelta(days=6),
            SeoScanRun.AuditFrequency.MONTHLY: timedelta(days=27),
        }.get(freq, timedelta(hours=20))
        if now - last_scheduled.started_at < min_gap:
            return {"status": "skipped", "reason": "interval_not_elapsed"}

    trigger_map = {
        SeoScanRun.AuditFrequency.DAILY: SeoScanRun.TriggerType.SCHEDULED_DAILY,
        SeoScanRun.AuditFrequency.WEEKLY: SeoScanRun.TriggerType.SCHEDULED_WEEKLY,
        SeoScanRun.AuditFrequency.MONTHLY: SeoScanRun.TriggerType.SCHEDULED_MONTHLY,
    }
    scan_run = SeoScanRun.objects.create(
        scan_key=f"scheduled:{freq}:{now:%Y-%m-%d}",
        trigger_type=trigger_map[freq],
        status=SeoScanRun.Status.QUEUED,
        target_scope="full_site",
    )
    execute_seo_audit(scan_run=scan_run)
    return {"status": scan_run.status, "scan_run_id": scan_run.pk}


@shared_task
def sync_seo_external_metrics_task() -> dict:
    """Optional scheduled sync for GSC & PageSpeed Insights when explicitly enabled by admin."""
    cfg = SeoSettings.get_solo()
    summary: dict[str, object] = {"gsc": "disabled", "psi": "disabled"}
    if cfg.gsc_enabled and cfg.gsc_site_url:
        try:
            summary["gsc"] = sync_search_console_data(days=28)
        except Exception as exc:
            summary["gsc"] = f"error: {exc}"
    if cfg.psi_enabled and cfg.public_base_url:
        try:
            base = normalize_base_url(cfg.public_base_url)
            summary["psi"] = {
                "mobile": measure_page_speed_insights(url=f"{base}/", page_type="home", strategy="mobile"),
                "desktop": measure_page_speed_insights(url=f"{base}/", page_type="home", strategy="desktop"),
            }
        except Exception as exc:
            summary["psi"] = f"error: {exc}"
    return summary
