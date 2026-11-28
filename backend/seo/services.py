from __future__ import annotations

import hashlib
import logging
from datetime import timedelta
from typing import Any

from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from admin_api.services import log_admin_action
from catalog.models import Category, Product, ProductImage
from seo.audit_engine import execute_seo_audit
from seo.models import (
    BlogArticle,
    SeoAlert,
    SeoNotification,
    SeoScanRun,
    SeoSettings,
)

logger = logging.getLogger(__name__)


def _build_scan_key(trigger_type: str, target_scope: str, target_url: str) -> str:
    raw = f"{trigger_type}:{target_scope}:{target_url or 'all'}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:40]


def enqueue_seo_audit(
    *,
    trigger_type: str = SeoScanRun.TriggerType.MANUAL,
    target_scope: str = "full_site",
    target_url: str = "",
    scan_key: str = "",
    actor=None,
    immediate: bool = False,
    respect_rate_limit: bool = True,
    crawl_mode: str = "auto",
) -> dict[str, Any]:
    """Queue or run an SEO audit with deduplication, rate limiting, and task tracking."""
    cfg = SeoSettings.get_solo()
    effective_key = scan_key or _build_scan_key(trigger_type, target_scope, target_url)

    # Deduplication: check if identical scan is already queued or running
    active_run = SeoScanRun.objects.filter(
        scan_key=effective_key,
        status__in=[SeoScanRun.Status.QUEUED, SeoScanRun.Status.RUNNING],
    ).first()
    if active_run:
        return {"deduplicated": True, "scan_run": active_run, "queued": False}

    # Rate limiting: prevent flood of repeated scans on rapid saves
    if respect_rate_limit:
        cooldown_cache_key = f"seo_audit_cooldown:{effective_key}"
        if cache.get(cooldown_cache_key):
            recent_run = SeoScanRun.objects.filter(scan_key=effective_key).order_by("-started_at").first()
            if recent_run:
                return {"rate_limited": True, "scan_run": recent_run, "queued": False}
        cache.set(cooldown_cache_key, "1", timeout=max(5, int(cfg.audit_rate_limit_seconds)))

    scan_run = SeoScanRun.objects.create(
        scan_key=effective_key,
        trigger_type=trigger_type,
        status=SeoScanRun.Status.QUEUED,
        target_scope=target_scope,
        target_url=target_url[:500],
        triggered_by=actor,
    )

    if immediate:
        execute_seo_audit(scan_run=scan_run, crawl_mode=crawl_mode)
        return {"deduplicated": False, "rate_limited": False, "scan_run": scan_run, "queued": False}

    from core.celery_utils import is_celery_broker_available
    from seo.tasks import run_seo_audit_task

    auto_signal_triggers = {
        SeoScanRun.TriggerType.PRODUCT_ADDED,
        SeoScanRun.TriggerType.PRODUCT_UPDATED,
        SeoScanRun.TriggerType.CATEGORY_UPDATED,
        SeoScanRun.TriggerType.ARTICLE_PUBLISHED,
    }
    fallback_mode = "django_ssr_client" if (trigger_type in auto_signal_triggers and crawl_mode == "auto") else crawl_mode

    if not is_celery_broker_available():
        logger.info("Celery broker offline for SEO scan #%s; running lightweight fallback (%s).", scan_run.pk, fallback_mode)
        execute_seo_audit(scan_run=scan_run, crawl_mode=fallback_mode)
        return {"deduplicated": False, "rate_limited": False, "scan_run": scan_run, "queued": False}

    try:
        async_result = run_seo_audit_task.delay(scan_run.pk, crawl_mode=crawl_mode)
        scan_run.celery_task_id = str(async_result.id or "")
        scan_run.save(update_fields=["celery_task_id"])
        return {"deduplicated": False, "rate_limited": False, "scan_run": scan_run, "queued": True}
    except Exception as exc:
        logger.warning("Celery broker unavailable for SEO scan #%s (%s); executing in-process fallback.", scan_run.pk, exc)
        execute_seo_audit(scan_run=scan_run, crawl_mode=fallback_mode)
        return {"deduplicated": False, "rate_limited": False, "scan_run": scan_run, "queued": False}


@transaction.atomic
def update_seo_settings(*, validated_data: dict[str, Any], actor, ip_address: str | None = None) -> SeoSettings:
    settings_obj = SeoSettings.get_solo()
    changed_fields: list[str] = []
    for key, val in validated_data.items():
        # Preserve existing secret fields if omitted/empty on partial update when masked
        if key in {"telegram_bot_token", "gsc_credentials_json", "gsc_oauth_client_secret", "gsc_oauth_refresh_token", "psi_api_key"}:
            if val in (None, ""):
                continue
        setattr(settings_obj, key, val)
        changed_fields.append(key)
    settings_obj.full_clean()
    settings_obj.save()

    log_admin_action(
        user=actor,
        action="update_seo_settings",
        resource_type="seo_settings",
        resource_id=str(settings_obj.pk),
        details={"changed_fields": changed_fields},
        ip_address=ip_address,
    )
    return settings_obj


def update_alert_status(
    *,
    alert: SeoAlert,
    new_status: str,
    actor,
    resolution_note: str = "",
    ip_address: str | None = None,
) -> SeoAlert:
    """Enforce rule: an alert CANNOT be marked Resolved without re-scanning and verifying disappearance."""
    if new_status == SeoAlert.Status.RESOLVED:
        raise ValidationError({
            "status": "لا يمكن تعيين حالة التنبيه كمحلول يدوياً إلا بعد إعادة الفحص والتحقق من اختفاء المشكلة فعلياً."
        })
    if new_status not in {
        SeoAlert.Status.NEW,
        SeoAlert.Status.IN_PROGRESS,
        SeoAlert.Status.IGNORED,
        SeoAlert.Status.NEEDS_MANUAL_REVIEW,
    }:
        raise ValidationError({"status": "حالة معالجة غير صالحة."})

    alert.status = new_status
    if resolution_note:
        alert.resolution_note = resolution_note.strip()[:1000]
    alert.save(update_fields=["status", "resolution_note"])

    log_admin_action(
        user=actor,
        action="update_seo_alert_status",
        resource_type="seo_alert",
        resource_id=str(alert.pk),
        details={"status": new_status, "affected_url": alert.affected_url},
        ip_address=ip_address,
    )
    return alert


def verify_and_resolve_alert(*, alert: SeoAlert, actor, ip_address: str | None = None) -> dict[str, Any]:
    """Re-audit the affected URL immediately and resolve only if the issue actually disappeared."""
    is_global = alert.affected_url in {"/sitemap.xml", "/robots.txt"}
    scope = "full_site" if is_global else "single_url"
    target_url = "" if is_global else alert.affected_url

    result = enqueue_seo_audit(
        trigger_type=SeoScanRun.TriggerType.VERIFY_ALERT,
        target_scope=scope,
        target_url=target_url,
        scan_key=f"verify:{alert.pk}:{timezone.now().timestamp()}",
        actor=actor,
        immediate=True,
        respect_rate_limit=False,
    )
    alert.refresh_from_db()
    log_admin_action(
        user=actor,
        action="verify_resolve_seo_alert",
        resource_type="seo_alert",
        resource_id=str(alert.pk),
        details={"resolved": alert.status == SeoAlert.Status.RESOLVED, "scan_run_id": result["scan_run"].pk},
        ip_address=ip_address,
    )
    return {
        "alert": alert,
        "resolved": alert.status == SeoAlert.Status.RESOLVED,
        "scan_run": result["scan_run"],
    }


def mark_notifications_read(*, notification_id: int | None = None, mark_all: bool = False) -> int:
    now = timezone.now()
    if mark_all:
        return SeoNotification.objects.filter(is_read=False).update(is_read=True, read_at=now)
    if notification_id is not None:
        return SeoNotification.objects.filter(pk=notification_id, is_read=False).update(is_read=True, read_at=now)
    return 0


@transaction.atomic
def update_product_seo(
    *,
    product: Product,
    validated_data: dict[str, Any],
    actor,
    ip_address: str | None = None,
) -> Product:
    image_alts = validated_data.pop("image_alts", None)
    for field in ("seo_title", "seo_description", "canonical_url", "robots_directive", "focus_keyword", "primary_image_alt", "affiliate_content", "description"):
        if field in validated_data:
            setattr(product, field, validated_data[field])
    product.save()

    if isinstance(image_alts, list):
        for item in image_alts:
            if isinstance(item, dict) and item.get("id"):
                ProductImage.objects.filter(pk=int(item["id"]), product=product).update(
                    alt_text=str(item.get("alt_text") or "")[:255]
                )

    log_admin_action(
        user=actor,
        action="update_product_seo",
        resource_type="product",
        resource_id=str(product.pk),
        details={"slug": product.slug},
        ip_address=ip_address,
    )
    return product


@transaction.atomic
def update_category_seo(
    *,
    category: Category,
    validated_data: dict[str, Any],
    actor,
    ip_address: str | None = None,
) -> Category:
    for field in ("description", "seo_title", "seo_description", "canonical_url", "robots_directive", "focus_keyword", "image_alt"):
        if field in validated_data:
            setattr(category, field, validated_data[field])
    category.save()
    log_admin_action(
        user=actor,
        action="update_category_seo",
        resource_type="category",
        resource_id=str(category.pk),
        details={"slug": category.slug},
        ip_address=ip_address,
    )
    return category
