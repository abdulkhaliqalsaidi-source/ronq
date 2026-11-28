from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urlencode

from django.utils import timezone

from core.http_client import HttpClientError, get_json
from seo.models import CoreWebVitalsRecord, SeoSettings

logger = logging.getLogger(__name__)

CWV_THRESHOLDS = {
    "lcp_good_ms": 2500.0,
    "lcp_poor_ms": 4000.0,
    "inp_good_ms": 200.0,
    "inp_poor_ms": 500.0,
    "cls_good": 0.1,
    "cls_poor": 0.25,
}


def classify_cwv_status(*, lcp_ms: float | None, inp_ms: float | None, cls: float | None) -> str:
    if lcp_ms is None and inp_ms is None and cls is None:
        return CoreWebVitalsRecord.VitalStatus.UNAVAILABLE
    if (
        (lcp_ms is not None and lcp_ms > CWV_THRESHOLDS["lcp_poor_ms"])
        or (inp_ms is not None and inp_ms > CWV_THRESHOLDS["inp_poor_ms"])
        or (cls is not None and cls > CWV_THRESHOLDS["cls_poor"])
    ):
        return CoreWebVitalsRecord.VitalStatus.POOR
    if (
        (lcp_ms is not None and lcp_ms > CWV_THRESHOLDS["lcp_good_ms"])
        or (inp_ms is not None and inp_ms > CWV_THRESHOLDS["inp_good_ms"])
        or (cls is not None and cls > CWV_THRESHOLDS["cls_good"])
    ):
        return CoreWebVitalsRecord.VitalStatus.NEEDS_IMPROVEMENT
    return CoreWebVitalsRecord.VitalStatus.GOOD


def measure_page_speed_insights(*, url: str, page_type: str = "other", strategy: str = "mobile") -> dict[str, Any]:
    """Fetch real Lighthouse Lab Data and CrUX Field Data from Google PageSpeed Insights v5 API."""
    cfg = SeoSettings.get_solo()
    if not cfg.psi_enabled:
        raise RuntimeError("قياس PageSpeed Insights غير مفعّل في إعدادات SEO.")
    if strategy not in {CoreWebVitalsRecord.Strategy.MOBILE, CoreWebVitalsRecord.Strategy.DESKTOP}:
        raise ValueError("يجب أن تكون المنصة mobile أو desktop.")

    params: dict[str, str] = {"url": url, "strategy": strategy, "category": "performance"}
    if (cfg.psi_api_key or "").strip():
        params["key"] = cfg.psi_api_key.strip()

    psi_endpoint = f"https://www.googleapis.com/pagespeedonline/v5/runPagespeed?{urlencode(params)}"
    _, payload = get_json(psi_endpoint, timeout=30)

    now = timezone.now()
    # 1. Lighthouse Lab Data (explicitly stored separately as psi_lab)
    lighthouse = payload.get("lighthouseResult") or {}
    audits = lighthouse.get("audits") or {}
    perf_cat = (lighthouse.get("categories") or {}).get("performance") or {}
    perf_score = round(float(perf_cat.get("score")) * 100) if perf_cat.get("score") is not None else None

    lcp_lab = audits.get("largest-contentful-paint", {}).get("numericValue")
    inp_lab = audits.get("interaction-to-next-paint", {}).get("numericValue") or audits.get("max-potential-fid", {}).get("numericValue")
    cls_lab = audits.get("cumulative-layout-shift", {}).get("numericValue")
    fcp_lab = audits.get("first-contentful-paint", {}).get("numericValue")
    ttfb_lab = audits.get("server-response-time", {}).get("numericValue")

    lab_record = CoreWebVitalsRecord.objects.create(
        url=url[:500],
        page_type=page_type,
        strategy=strategy,
        data_source=CoreWebVitalsRecord.DataSource.PSI_LAB,
        lcp_ms=float(lcp_lab) if lcp_lab is not None else None,
        inp_ms=float(inp_lab) if inp_lab is not None else None,
        cls=float(cls_lab) if cls_lab is not None else None,
        fcp_ms=float(fcp_lab) if fcp_lab is not None else None,
        ttfb_ms=float(ttfb_lab) if ttfb_lab is not None else None,
        performance_score=perf_score,
        status=classify_cwv_status(lcp_ms=lcp_lab, inp_ms=inp_lab, cls=cls_lab),
        raw_metrics={"source": "lighthouse_lab"},
        measured_at=now,
    )

    # 2. Chrome UX Report Real User Field Data (strictly separated as crux_field)
    loading_exp = payload.get("loadingExperience") or {}
    field_metrics = loading_exp.get("metrics") or {}
    field_record: CoreWebVitalsRecord | None = None
    if field_metrics:
        lcp_f = (field_metrics.get("LARGEST_CONTENTFUL_PAINT_MS") or {}).get("percentile")
        inp_f = (field_metrics.get("INTERACTION_TO_NEXT_PAINT") or {}).get("percentile")
        cls_raw = (field_metrics.get("CUMULATIVE_LAYOUT_SHIFT_SCORE") or {}).get("percentile")
        cls_f = (float(cls_raw) / 100.0) if cls_raw is not None else None
        fcp_f = (field_metrics.get("FIRST_CONTENTFUL_PAINT_MS") or {}).get("percentile")
        ttfb_f = (field_metrics.get("EXPERIMENTAL_TIME_TO_FIRST_BYTE") or {}).get("percentile")
        field_record = CoreWebVitalsRecord.objects.create(
            url=url[:500],
            page_type=page_type,
            strategy=strategy,
            data_source=CoreWebVitalsRecord.DataSource.CRUX_FIELD,
            lcp_ms=float(lcp_f) if lcp_f is not None else None,
            inp_ms=float(inp_f) if inp_f is not None else None,
            cls=cls_f,
            fcp_ms=float(fcp_f) if fcp_f is not None else None,
            ttfb_ms=float(ttfb_f) if ttfb_f is not None else None,
            performance_score=None,
            status=classify_cwv_status(lcp_ms=lcp_f, inp_ms=inp_f, cls=cls_f),
            raw_metrics={"source": "crux_field", "overall_category": loading_exp.get("overall_category")},
            measured_at=now,
        )

    cfg.psi_last_synced_at = now
    cfg.save(update_fields=["psi_last_synced_at"])
    return {"lab_record_id": lab_record.pk, "field_record_id": field_record.pk if field_record else None}


def get_cwv_dashboard_summary() -> dict[str, Any]:
    """Return latest Lab Data and Field Data separately without mixing sources."""
    cfg = SeoSettings.get_solo()
    lab_records = list(
        CoreWebVitalsRecord.objects.filter(data_source=CoreWebVitalsRecord.DataSource.PSI_LAB)
        .order_by("-measured_at")[:50]
    )
    field_records = list(
        CoreWebVitalsRecord.objects.filter(data_source=CoreWebVitalsRecord.DataSource.CRUX_FIELD)
        .order_by("-measured_at")[:50]
    )

    def _serialize(rec: CoreWebVitalsRecord) -> dict[str, Any]:
        return {
            "id": rec.pk,
            "url": rec.url,
            "page_type": rec.page_type,
            "strategy": rec.strategy,
            "data_source": rec.data_source,
            "lcp_ms": rec.lcp_ms,
            "inp_ms": rec.inp_ms,
            "cls": rec.cls,
            "fcp_ms": rec.fcp_ms,
            "ttfb_ms": rec.ttfb_ms,
            "performance_score": rec.performance_score,
            "status": rec.status,
            "measured_at": rec.measured_at,
        }

    def _latest_by_strategy(records: list[CoreWebVitalsRecord], strategy: str) -> dict[str, Any] | None:
        for rec in records:
            if rec.strategy == strategy:
                return _serialize(rec)
        return None

    return {
        "psi_enabled": cfg.psi_enabled,
        "last_synced_at": cfg.psi_last_synced_at,
        "thresholds": CWV_THRESHOLDS,
        "has_lab_data": len(lab_records) > 0,
        "has_field_data": len(field_records) > 0,
        "lab_summary": {
            "mobile": _latest_by_strategy(lab_records, CoreWebVitalsRecord.Strategy.MOBILE),
            "desktop": _latest_by_strategy(lab_records, CoreWebVitalsRecord.Strategy.DESKTOP),
        },
        "field_summary": {
            "mobile": _latest_by_strategy(field_records, CoreWebVitalsRecord.Strategy.MOBILE),
            "desktop": _latest_by_strategy(field_records, CoreWebVitalsRecord.Strategy.DESKTOP),
        },
        "lab_records": [_serialize(r) for r in lab_records],
        "field_records": [_serialize(r) for r in field_records],
    }
