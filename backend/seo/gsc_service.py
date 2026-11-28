from __future__ import annotations

import json
import logging
from datetime import date, timedelta
from typing import Any
from urllib.parse import quote

import jwt
from django.db import transaction
from django.db.models import Avg, Sum
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from core.http_client import HttpClientError, post_json
from seo.models import SearchConsoleMetric, SearchConsoleQueryMetric, SeoSettings, UrlInspectionRecord

logger = logging.getLogger(__name__)

GSC_SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"


class GscConfigurationError(RuntimeError):
    """Raised when Google Search Console credentials or property are not configured."""


def get_gsc_connection_status() -> dict[str, Any]:
    cfg = SeoSettings.get_solo()
    has_sa = bool((cfg.gsc_credentials_json or "").strip())
    has_oauth = bool((cfg.gsc_oauth_client_id or "").strip() and (cfg.gsc_oauth_client_secret or "").strip() and (cfg.gsc_oauth_refresh_token or "").strip())
    configured = bool(cfg.gsc_enabled and (cfg.gsc_site_url or "").strip() and (has_sa or has_oauth))
    return {
        "enabled": cfg.gsc_enabled,
        "configured": configured,
        "site_url": cfg.gsc_site_url,
        "auth_mode": "service_account" if has_sa else ("oauth2" if has_oauth else "unconfigured"),
        "requires_manual_configuration": not configured,
        "last_synced_at": cfg.gsc_last_synced_at,
        "last_error": cfg.gsc_last_error,
    }


def _obtain_gsc_access_token(cfg: SeoSettings) -> str:
    if not cfg.gsc_enabled:
        raise GscConfigurationError("الربط مع Google Search Console غير مفعّل في الإعدادات.")
    if not (cfg.gsc_site_url or "").strip():
        raise GscConfigurationError("يرجى إدخال عنوان الخاصية (Site URL / sc-domain) في إعدادات Search Console.")

    sa_raw = (cfg.gsc_credentials_json or "").strip()
    if sa_raw:
        try:
            sa = json.loads(sa_raw)
            client_email = sa["client_email"]
            private_key = sa["private_key"]
            token_uri = sa.get("token_uri") or GOOGLE_TOKEN_URL
        except (json.JSONDecodeError, KeyError) as exc:
            raise GscConfigurationError("ملف Service Account JSON غير مكتمل أو غير صالح.") from exc

        now_ts = int(timezone.now().timestamp())
        assertion = jwt.encode(
            {
                "iss": client_email,
                "scope": GSC_SCOPE,
                "aud": token_uri,
                "iat": now_ts,
                "exp": now_ts + 3600,
            },
            private_key,
            algorithm="RS256",
        )
        # OAuth token endpoint expects x-www-form-urlencoded; send standard urllib request
        from urllib.parse import urlencode
        from urllib.request import Request, urlopen

        body = urlencode({
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": assertion,
        }).encode("utf-8")
        req = Request(token_uri, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"}, method="POST")
        try:
            with urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["access_token"]
        except Exception as exc:
            raise GscConfigurationError(f"فشل الحصول على رمز الوصول من Google OAuth2: {exc}") from exc

    if cfg.gsc_oauth_client_id and cfg.gsc_oauth_client_secret and cfg.gsc_oauth_refresh_token:
        from urllib.parse import urlencode
        from urllib.request import Request, urlopen

        body = urlencode({
            "client_id": cfg.gsc_oauth_client_id.strip(),
            "client_secret": cfg.gsc_oauth_client_secret.strip(),
            "refresh_token": cfg.gsc_oauth_refresh_token.strip(),
            "grant_type": "refresh_token",
        }).encode("utf-8")
        req = Request(GOOGLE_TOKEN_URL, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"}, method="POST")
        try:
            with urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["access_token"]
        except Exception as exc:
            raise GscConfigurationError(f"فشل تحديث رمز OAuth2 لـ Google Search Console: {exc}") from exc

    raise GscConfigurationError("يتطلب ربط Google Search Console إعداد Service Account JSON أو OAuth2 يدوياً.")


def sync_search_console_data(*, days: int = 28) -> dict[str, Any]:
    """Import real Search Analytics data from Google Search Console API. Never invents data."""
    cfg = SeoSettings.get_solo()
    try:
        token = _obtain_gsc_access_token(cfg)
    except GscConfigurationError as exc:
        cfg.gsc_last_error = str(exc)
        cfg.save(update_fields=["gsc_last_error"])
        raise

    end_date = timezone.localdate() - timedelta(days=1)
    start_date = end_date - timedelta(days=max(7, min(days, 90)) - 1)
    encoded_site = quote(cfg.gsc_site_url.strip(), safe="")
    endpoint = f"https://www.googleapis.com/webmasters/v3/sites/{encoded_site}/searchAnalytics/query"
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Page + Device + Country + Date breakdown
    _, page_resp = post_json(
        endpoint,
        {
            "startDate": start_date.isoformat(),
            "endDate": end_date.isoformat(),
            "dimensions": ["date", "page", "device", "country"],
            "rowLimit": 2500,
        },
        headers=headers,
        timeout=20,
    )
    # 2. Query + Page + Date breakdown
    _, query_resp = post_json(
        endpoint,
        {
            "startDate": start_date.isoformat(),
            "endDate": end_date.isoformat(),
            "dimensions": ["date", "query", "page"],
            "rowLimit": 2500,
        },
        headers=headers,
        timeout=20,
    )

    page_rows = page_resp.get("rows") or []
    query_rows = query_resp.get("rows") or []
    imported_pages = 0
    imported_queries = 0

    with transaction.atomic():
        for row in page_rows:
            keys = row.get("keys") or []
            if len(keys) < 4:
                continue
            row_date = date.fromisoformat(keys[0])
            SearchConsoleMetric.objects.update_or_create(
                date=row_date,
                page_url=keys[1][:500],
                device=keys[2][:20],
                country=keys[3][:10],
                defaults={
                    "clicks": int(row.get("clicks", 0)),
                    "impressions": int(row.get("impressions", 0)),
                    "ctr": float(row.get("ctr", 0.0)),
                    "position": float(row.get("position", 0.0)),
                },
            )
            imported_pages += 1

        for row in query_rows:
            keys = row.get("keys") or []
            if len(keys) < 3:
                continue
            row_date = date.fromisoformat(keys[0])
            SearchConsoleQueryMetric.objects.update_or_create(
                date=row_date,
                query=keys[1][:300],
                page_url=keys[2][:500],
                defaults={
                    "clicks": int(row.get("clicks", 0)),
                    "impressions": int(row.get("impressions", 0)),
                    "ctr": float(row.get("ctr", 0.0)),
                    "position": float(row.get("position", 0.0)),
                },
            )
            imported_queries += 1

        cfg.gsc_last_synced_at = timezone.now()
        cfg.gsc_last_error = ""
        cfg.save(update_fields=["gsc_last_synced_at", "gsc_last_error"])

    return {
        "synced_at": cfg.gsc_last_synced_at,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "page_rows_imported": imported_pages,
        "query_rows_imported": imported_queries,
    }


def inspect_url_in_search_console(*, inspection_url: str) -> UrlInspectionRecord:
    """Call Google URL Inspection API and persist real Google indexing status separately from internal crawl."""
    cfg = SeoSettings.get_solo()
    token = _obtain_gsc_access_token(cfg)
    endpoint = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
    _, resp = post_json(
        endpoint,
        {
            "inspectionUrl": inspection_url.strip(),
            "siteUrl": cfg.gsc_site_url.strip(),
            "languageCode": "ar",
        },
        headers={"Authorization": f"Bearer {token}"},
        timeout=20,
    )
    result = resp.get("inspectionResult") or {}
    index_res = result.get("indexStatusResult") or {}
    mobile_res = result.get("mobileUsabilityResult") or {}
    rich_res = result.get("richResultsResult") or {}
    last_crawl = parse_datetime(index_res.get("lastCrawlTime") or "") if index_res.get("lastCrawlTime") else None

    record, _ = UrlInspectionRecord.objects.update_or_create(
        inspected_url=inspection_url.strip()[:500],
        defaults={
            "verdict": str(index_res.get("verdict", ""))[:50],
            "coverage_state": str(index_res.get("coverageState", ""))[:200],
            "indexing_state": str(index_res.get("indexingState", ""))[:100],
            "last_crawl_time": last_crawl,
            "google_canonical": str(index_res.get("googleCanonical", ""))[:500],
            "user_canonical": str(index_res.get("userCanonical", ""))[:500],
            "mobile_usability_verdict": str(mobile_res.get("verdict", ""))[:50],
            "rich_results_verdict": str(rich_res.get("verdict", ""))[:50],
            "raw_payload": result,
        },
    )
    return record


def get_gsc_dashboard_analytics(*, days: int = 28) -> dict[str, Any]:
    """Aggregate imported GSC data cleanly without inventing any metrics when disconnected."""
    status_info = get_gsc_connection_status()
    today = timezone.localdate()
    recent_start = today - timedelta(days=days)
    prev_start = recent_start - timedelta(days=days)

    recent_metrics = SearchConsoleMetric.objects.filter(date__gte=recent_start)
    totals = recent_metrics.aggregate(
        total_clicks=Sum("clicks"),
        total_impressions=Sum("impressions"),
        avg_ctr=Avg("ctr"),
        avg_position=Avg("position"),
    )
    total_clicks = int(totals["total_clicks"] or 0)
    total_impressions = int(totals["total_impressions"] or 0)
    avg_ctr = round((total_clicks / total_impressions) * 100, 2) if total_impressions > 0 else 0.0
    avg_position = round(float(totals["avg_position"] or 0.0), 2)

    top_pages = list(
        recent_metrics.values("page_url")
        .annotate(clicks=Sum("clicks"), impressions=Sum("impressions"), avg_pos=Avg("position"))
        .order_by("-clicks", "-impressions")[:20]
    )
    for row in top_pages:
        imp = int(row["impressions"] or 0)
        clk = int(row["clicks"] or 0)
        row["ctr_pct"] = round((clk / imp) * 100, 2) if imp else 0.0
        row["avg_pos"] = round(float(row["avg_pos"] or 0.0), 2)

    high_imp_low_ctr = [row for row in top_pages if row["impressions"] >= 50 and row["ctr_pct"] < 2.5][:15]

    # Period-over-period comparison for pages losing traffic
    prev_pages = {
        r["page_url"]: int(r["clicks"] or 0)
        for r in SearchConsoleMetric.objects.filter(date__gte=prev_start, date__lt=recent_start)
        .values("page_url")
        .annotate(clicks=Sum("clicks"))
    }
    pages_losing_traffic: list[dict[str, Any]] = []
    for row in top_pages:
        prev_clicks = prev_pages.get(row["page_url"], 0)
        if prev_clicks >= 10 and row["clicks"] < prev_clicks * 0.75:
            pages_losing_traffic.append({
                "page_url": row["page_url"],
                "current_clicks": row["clicks"],
                "previous_clicks": prev_clicks,
                "drop_pct": round(((prev_clicks - row["clicks"]) / prev_clicks) * 100, 1),
            })

    by_device = list(
        recent_metrics.exclude(device="").values("device")
        .annotate(clicks=Sum("clicks"), impressions=Sum("impressions"), avg_pos=Avg("position"))
        .order_by("-clicks")
    )
    by_country = list(
        recent_metrics.exclude(country="").values("country")
        .annotate(clicks=Sum("clicks"), impressions=Sum("impressions"), avg_pos=Avg("position"))
        .order_by("-clicks")[:15]
    )

    recent_queries = SearchConsoleQueryMetric.objects.filter(date__gte=recent_start)
    top_queries = list(
        recent_queries.values("query")
        .annotate(clicks=Sum("clicks"), impressions=Sum("impressions"), avg_pos=Avg("position"))
        .order_by("-impressions", "-clicks")[:30]
    )
    for q in top_queries:
        imp = int(q["impressions"] or 0)
        clk = int(q["clicks"] or 0)
        q["ctr_pct"] = round((clk / imp) * 100, 2) if imp else 0.0
        q["avg_pos"] = round(float(q["avg_pos"] or 0.0), 2)

    prev_queries_map = {
        r["query"]: {"clicks": int(r["clicks"] or 0), "avg_pos": float(r["avg_pos"] or 0.0)}
        for r in SearchConsoleQueryMetric.objects.filter(date__gte=prev_start, date__lt=recent_start)
        .values("query")
        .annotate(clicks=Sum("clicks"), avg_pos=Avg("position"))
    }
    new_queries = [q for q in top_queries if q["query"] not in prev_queries_map and q["impressions"] >= 5][:15]
    improved_queries = []
    declined_queries = []
    for q in top_queries:
        prev = prev_queries_map.get(q["query"])
        if not prev:
            continue
        delta = round(prev["avg_pos"] - q["avg_pos"], 2)  # positive means improved toward position 1
        if delta >= 1.5:
            improved_queries.append({**q, "position_delta": delta})
        elif delta <= -1.5:
            declined_queries.append({**q, "position_delta": delta})

    inspections = list(
        UrlInspectionRecord.objects.values(
            "inspected_url", "verdict", "coverage_state", "indexing_state",
            "last_crawl_time", "google_canonical", "user_canonical",
            "mobile_usability_verdict", "rich_results_verdict", "inspected_at",
        )[:25]
    )

    return {
        "connection": status_info,
        "has_data": total_impressions > 0 or total_clicks > 0,
        "summary": {
            "total_clicks": total_clicks,
            "total_impressions": total_impressions,
            "avg_ctr_pct": avg_ctr,
            "avg_position": avg_position,
        },
        "top_queries": top_queries,
        "high_impression_queries": [q for q in top_queries if q["impressions"] >= 100][:15],
        "new_queries": new_queries,
        "improved_queries": improved_queries[:15],
        "declined_queries": declined_queries[:15],
        "top_pages": top_pages,
        "high_impressions_low_ctr_pages": high_imp_low_ctr,
        "pages_losing_traffic": pages_losing_traffic,
        "by_device": by_device,
        "by_country": by_country,
        "url_inspections": inspections,
    }
