from __future__ import annotations

from typing import Any

from django.db.models import Count, OuterRef, Q, QuerySet, Subquery
from django.utils import timezone

from catalog.models import Category, Product
from core.models import StaticPage
from seo.cwv_service import get_cwv_dashboard_summary
from seo.gsc_service import get_gsc_connection_status
from seo.models import (
    BlogArticle,
    SeoAlert,
    SeoNotification,
    SeoOverviewSnapshot,
    SeoPageAuditResult,
    SeoRecommendation,
    SeoScanRun,
    SeoSettings,
)
from seo.sitemaps import get_sitemap_health_summary


def get_seo_settings() -> SeoSettings:
    return SeoSettings.get_solo()


def get_seo_overview_data() -> dict[str, Any]:
    """Compute all 17 genuine SEO Overview Dashboard KPIs plus historical trend charts."""
    total_products = Product.objects.filter(is_active=True).count()
    total_categories = Category.objects.filter(is_active=True).count()
    total_articles = BlogArticle.objects.filter(is_published=True).count()
    total_static_pages = StaticPage.objects.filter(is_published=True).count()

    # Latest scan & latest per-URL audit results
    latest_scan = (
        SeoScanRun.objects.filter(status__in=[SeoScanRun.Status.COMPLETED, SeoScanRun.Status.PARTIAL])
        .order_by("-started_at")
        .first()
    )
    latest_page_qs = (
        SeoPageAuditResult.objects.filter(scan_run=latest_scan)
        if latest_scan
        else SeoPageAuditResult.objects.none()
    )

    # DB-level counts ensure real numbers even before first full crawl, combined with latest crawl findings
    products_missing_title = Product.objects.filter(is_active=True, seo_title="").count()
    categories_missing_title = Category.objects.filter(is_active=True, seo_title="").count()
    articles_missing_title = BlogArticle.objects.filter(is_published=True, seo_title="").count()
    pages_missing_title = StaticPage.objects.filter(is_published=True, meta_title="").count()
    missing_title_total = products_missing_title + categories_missing_title + articles_missing_title + pages_missing_title

    products_missing_desc = Product.objects.filter(is_active=True, seo_description="").count()
    categories_missing_desc = Category.objects.filter(is_active=True, seo_description="").count()
    articles_missing_desc = BlogArticle.objects.filter(is_published=True, seo_description="").count()
    pages_missing_desc = StaticPage.objects.filter(is_published=True, meta_description="").count()
    missing_desc_total = products_missing_desc + categories_missing_desc + articles_missing_desc + pages_missing_desc

    products_missing_alt = Product.objects.filter(is_active=True, primary_image_alt="").count()
    articles_missing_alt = BlogArticle.objects.filter(is_published=True).exclude(featured_image="").filter(featured_image_alt="").count()

    if latest_scan:
        indexable_pages = latest_page_qs.filter(is_indexable=True).count()
        canonical_issues = latest_page_qs.filter(canonical_valid=False).count()
        duplicate_content = latest_page_qs.filter(is_duplicate_content=True).count()
        structured_data_errors = latest_page_qs.filter(structured_data_valid=False).count()
        broken_links_pages = latest_page_qs.filter(broken_links_count__gt=0).count()
        missing_h1 = latest_page_qs.filter(h1_count=0).count()
        crawled_missing_alt = latest_page_qs.filter(images_missing_alt__gt=0).count()
        thin_content = latest_page_qs.filter(is_thin_content=True).count()
        images_missing_alt_count = max(crawled_missing_alt, products_missing_alt + articles_missing_alt)
    else:
        # Real DB estimate of indexable routes prior to initial scan
        indexable_pages = (
            1  # homepage
            + 3  # /about, /customer-care, /affiliate-disclosure
            + 1  # /blog
            + Product.objects.filter(is_active=True).exclude(robots_directive__icontains="noindex").count()
            + Category.objects.filter(is_active=True).exclude(robots_directive__icontains="noindex").count()
            + BlogArticle.objects.filter(is_published=True).exclude(robots_directive__icontains="noindex").count()
            + total_static_pages
        )
        canonical_issues = 0
        duplicate_content = 0
        structured_data_errors = 0
        broken_links_pages = 0
        missing_h1 = 0
        images_missing_alt_count = products_missing_alt + articles_missing_alt
        thin_content = Product.objects.filter(is_active=True, description="").count()

    sitemap_health = get_sitemap_health_summary()
    gsc_status = get_gsc_connection_status()
    cwv_summary = get_cwv_dashboard_summary()

    # Active alert counts by severity
    open_alerts_qs = SeoAlert.objects.exclude(status__in=[SeoAlert.Status.RESOLVED, SeoAlert.Status.IGNORED])
    sev_rows = open_alerts_qs.values("severity").annotate(total=Count("id"))
    sev_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for row in sev_rows:
        sev_counts[row["severity"]] = row["total"]

    # Historical snapshots for evolution chart (chronological order)
    snapshots = list(
        SeoOverviewSnapshot.objects.order_by("-recorded_at")
        .values(
            "recorded_at",
            "total_indexable_pages",
            "avg_seo_score",
            "missing_title_count",
            "missing_description_count",
            "canonical_issues_count",
            "duplicate_content_count",
            "structured_data_errors_count",
            "broken_links_count",
            "thin_content_count",
        )[:30]
    )
    snapshots.reverse()

    unread_notifications = SeoNotification.objects.filter(is_read=False).count()
    pending_recommendations = SeoRecommendation.objects.filter(status=SeoRecommendation.Status.PENDING).count()

    return {
        "counts": {
            "indexable_pages": indexable_pages,
            "products": total_products,
            "categories": total_categories,
            "articles": total_articles,
            "static_pages": total_static_pages,
        },
        "issues": {
            "missing_seo_title": missing_title_total,
            "missing_meta_description": missing_desc_total,
            "canonical_issues": canonical_issues,
            "duplicate_content": duplicate_content,
            "structured_data_errors": structured_data_errors,
            "broken_links": broken_links_pages,
            "missing_h1": missing_h1,
            "images_missing_alt": images_missing_alt_count,
            "thin_content": thin_content,
        },
        "alerts_summary": {
            "open_total": sum(sev_counts.values()),
            "by_severity": sev_counts,
            "unread_notifications": unread_notifications,
            "pending_recommendations": pending_recommendations,
        },
        "integrations": {
            "sitemap": {
                "enabled": sitemap_health["sitemap_enabled"],
                "ok": sitemap_health["sitemap_ok"],
                "total_urls": sitemap_health["total_urls"],
                "url": sitemap_health["sitemap_index_url"],
            },
            "robots": {
                "ok": sitemap_health["robots_ok"],
                "site_indexing_enabled": sitemap_health["site_indexing_enabled"],
                "blocks_important": sitemap_health["robots_blocks_important"],
                "url": sitemap_health["robots_url"],
            },
            "gsc": gsc_status,
            "cwv": {
                "psi_enabled": cwv_summary["psi_enabled"],
                "last_synced_at": cwv_summary["last_synced_at"],
                "has_lab_data": cwv_summary["has_lab_data"],
                "has_field_data": cwv_summary["has_field_data"],
                "mobile_lab": cwv_summary["lab_summary"]["mobile"],
                "desktop_lab": cwv_summary["lab_summary"]["desktop"],
                "mobile_field": cwv_summary["field_summary"]["mobile"],
                "desktop_field": cwv_summary["field_summary"]["desktop"],
            },
        },
        "latest_scan": {
            "id": latest_scan.pk,
            "score": latest_scan.score,
            "pages_scanned": latest_scan.pages_scanned,
            "started_at": latest_scan.started_at,
            "finished_at": latest_scan.finished_at,
            "render_mode": latest_scan.render_mode,
        } if latest_scan else None,
        "history_chart": snapshots,
    }


def list_scan_runs() -> QuerySet[SeoScanRun]:
    return SeoScanRun.objects.select_related("triggered_by").order_by("-started_at")


def list_page_audit_results(
    *,
    scan_run_id: int | None = None,
    page_type: str | None = None,
    indexable: str | None = None,
    search: str | None = None,
) -> QuerySet[SeoPageAuditResult]:
    if scan_run_id:
        qs = SeoPageAuditResult.objects.filter(scan_run_id=scan_run_id)
    else:
        latest = (
            SeoScanRun.objects.filter(status__in=[SeoScanRun.Status.COMPLETED, SeoScanRun.Status.PARTIAL])
            .order_by("-started_at")
            .values_list("id", flat=True)
            .first()
        )
        qs = SeoPageAuditResult.objects.filter(scan_run_id=latest) if latest else SeoPageAuditResult.objects.none()

    if page_type:
        qs = qs.filter(page_type=page_type)
    if indexable in {"true", "1"}:
        qs = qs.filter(is_indexable=True)
    elif indexable in {"false", "0"}:
        qs = qs.filter(is_indexable=False)
    if search:
        q = search.strip()
        qs = qs.filter(Q(url_path__icontains=q) | Q(title__icontains=q))
    return qs.order_by("seo_score", "url_path")


def list_seo_alerts(
    *,
    severity: str | None = None,
    status: str | None = None,
    page_type: str | None = None,
    issue_type: str | None = None,
    search: str | None = None,
) -> QuerySet[SeoAlert]:
    qs = SeoAlert.objects.select_related("last_scan_run", "resolved_by_scan").order_by("-detected_at")
    if severity:
        qs = qs.filter(severity=severity)
    if status:
        qs = qs.filter(status=status)
    if page_type:
        qs = qs.filter(page_type=page_type)
    if issue_type:
        qs = qs.filter(issue_type=issue_type)
    if search:
        q = search.strip()
        qs = qs.filter(Q(title__icontains=q) | Q(affected_url__icontains=q) | Q(description__icontains=q))
    return qs


def list_seo_notifications(
    *,
    unread_only: bool = False,
    severity: str | None = None,
    status_snapshot: str | None = None,
    page_type: str | None = None,
    search: str | None = None,
) -> QuerySet[SeoNotification]:
    qs = SeoNotification.objects.select_related("alert", "scan_run").order_by("-created_at")
    if unread_only:
        qs = qs.filter(is_read=False)
    if severity:
        qs = qs.filter(severity=severity)
    if status_snapshot:
        qs = qs.filter(status_snapshot=status_snapshot)
    if page_type:
        qs = qs.filter(page_type=page_type)
    if search:
        q = search.strip()
        qs = qs.filter(Q(title__icontains=q) | Q(message__icontains=q))
    return qs


def list_seo_recommendations(
    *,
    status: str | None = None,
    priority: str | None = None,
    target_type: str | None = None,
    search: str | None = None,
) -> QuerySet[SeoRecommendation]:
    qs = SeoRecommendation.objects.select_related("alert", "reviewed_by").order_by("-created_at")
    if status:
        qs = qs.filter(status=status)
    if priority:
        qs = qs.filter(priority=priority)
    if target_type:
        qs = qs.filter(target_type=target_type)
    if search:
        q = search.strip()
        qs = qs.filter(Q(problem_summary__icontains=q) | Q(recommendation_text__icontains=q) | Q(affected_url__icontains=q))
    return qs


def list_blog_articles(*, published_only: bool = False, category_slug: str | None = None, search: str | None = None) -> QuerySet[BlogArticle]:
    qs = BlogArticle.objects.select_related("category").prefetch_related("related_products")
    if published_only:
        qs = qs.filter(is_published=True)
    if category_slug:
        qs = qs.filter(category__slug=category_slug)
    if search:
        q = search.strip()
        qs = qs.filter(Q(title__icontains=q) | Q(title_en__icontains=q) | Q(excerpt__icontains=q))
    return qs.order_by("-published_at", "-created_at")


def list_products_for_seo(*, search: str | None = None, missing_only: bool = False) -> QuerySet[Product]:
    qs = Product.objects.select_related("category", "brand").prefetch_related("images").order_by("-created_at")
    if search:
        q = search.strip()
        qs = qs.filter(Q(name__icontains=q) | Q(name_en__icontains=q) | Q(slug__icontains=q))
    if missing_only:
        qs = qs.filter(Q(seo_title="") | Q(seo_description="") | Q(primary_image_alt=""))
    return qs


def list_categories_for_seo(*, search: str | None = None) -> QuerySet[Category]:
    qs = Category.objects.select_related("parent").order_by("sort_order", "name")
    if search:
        q = search.strip()
        qs = qs.filter(Q(name__icontains=q) | Q(name_en__icontains=q) | Q(slug__icontains=q))
    return qs
