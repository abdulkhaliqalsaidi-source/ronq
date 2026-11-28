from __future__ import annotations

import hashlib
import logging
import re
import time
import urllib.error
import urllib.request
from collections import defaultdict, deque
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin, urlsplit

from django.conf import settings
from django.test import Client as DjangoTestClient
from django.utils import timezone

from affiliate.models import ProductOffer
from affiliate.services import safe_offer_destination
from catalog.models import Brand, Category, Product
from core.models import StaticPage
from seo.models import (
    BlogArticle,
    CoreWebVitalsRecord,
    SeoAlert,
    SeoOverviewSnapshot,
    SeoPageAuditResult,
    SeoScanRun,
    SeoSettings,
)
from seo.notifications_service import dispatch_seo_notification
from seo.sitemaps import get_sitemap_health_summary
from seo.structured_data_validator import validate_html_structured_data

logger = logging.getLogger(__name__)


class _SeoHtmlParser(HTMLParser):
    """Extract SEO, heading, image, link, and text metrics from raw HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_title = False
        self.skip_depth = 0
        self.current_heading_tag: str | None = None
        self.current_heading_buf: list[str] = []
        self.title_parts: list[str] = []
        self.meta_description = ""
        self.robots_meta = ""
        self.viewport_meta = ""
        self.canonical_url = ""
        self.headings: list[dict[str, str]] = []
        self.images: list[dict[str, Any]] = []
        self.links: list[dict[str, str]] = []
        self.text_chunks: list[str] = []
        self.has_breadcrumb_nav = False
        self.app_root_inner_text = False
        self._in_app_root = False
        self._app_root_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if t in {"script", "style", "noscript", "svg"}:
            self.skip_depth += 1
        elif t == "title":
            self.in_title = True
        elif t == "meta":
            name = attr_map.get("name", "").lower().strip()
            if name == "description":
                self.meta_description = attr_map.get("content", "").strip()
            elif name == "robots":
                self.robots_meta = attr_map.get("content", "").strip()
            elif name == "viewport":
                self.viewport_meta = attr_map.get("content", "").strip()
        elif t == "link":
            rels = {r.lower() for r in attr_map.get("rel", "").split()}
            if "canonical" in rels and attr_map.get("href"):
                self.canonical_url = attr_map["href"].strip()
        elif t in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.current_heading_tag = t
            self.current_heading_buf = []
        elif t == "img":
            alt = attr_map.get("alt")
            self.images.append({
                "src": attr_map.get("src", "").strip(),
                "has_alt_attr": alt is not None,
                "alt": (alt or "").strip(),
            })
        elif t == "a":
            self.links.append({
                "href": attr_map.get("href", "").strip(),
                "rel": attr_map.get("rel", "").lower().strip(),
            })
        elif t == "nav":
            aria = attr_map.get("aria-label", "").lower()
            cls = attr_map.get("class", "").lower()
            if "breadcrumb" in aria or "breadcrumb" in cls or "مسار التصفح" in aria:
                self.has_breadcrumb_nav = True

        if attr_map.get("id") in {"app", "__nuxt"} and not self._in_app_root:
            self._in_app_root = True
            self._app_root_depth = 1
        elif self._in_app_root and t not in {"meta", "link", "img", "br", "hr", "input"}:
            self._app_root_depth += 1

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.current_heading_tag:
            self.current_heading_buf.append(data)
        if self.skip_depth == 0:
            cleaned = data.strip()
            if cleaned:
                self.text_chunks.append(cleaned)
                if self._in_app_root:
                    self.app_root_inner_text = True

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in {"script", "style", "noscript", "svg"} and self.skip_depth > 0:
            self.skip_depth -= 1
        elif t == "title":
            self.in_title = False
        elif t == self.current_heading_tag:
            text = re.sub(r"\s+", " ", "".join(self.current_heading_buf)).strip()
            self.headings.append({"tag": t, "text": text})
            self.current_heading_tag = None
            self.current_heading_buf = []

        if self._in_app_root and t not in {"meta", "link", "img", "br", "hr", "input"}:
            self._app_root_depth -= 1
            if self._app_root_depth <= 0:
                self._in_app_root = False


class _RecordingRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, hops: list[dict[str, Any]]) -> None:
        super().__init__()
        self.hops = hops

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.hops.append({"from": req.full_url, "to": newurl, "status": code})
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _fetch_live_http(url: str, timeout: int = 12) -> dict[str, Any]:
    hops: list[dict[str, Any]] = []
    opener = urllib.request.build_opener(_RecordingRedirectHandler(hops))
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "RawnaqSEOAuditBot/1.0 (+https://rawnaq.sa)",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    t0 = time.perf_counter()
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw_bytes = resp.read(2 * 1024 * 1024)
            elapsed_ms = int((time.perf_counter() - t0) * 1000)
            return {
                "ok": True,
                "status_code": resp.status,
                "headers": {k.lower(): v for k, v in resp.headers.items()},
                "html": raw_bytes.decode("utf-8", errors="replace"),
                "html_bytes": len(raw_bytes),
                "response_time_ms": elapsed_ms,
                "redirect_chain": hops,
                "final_url": resp.geturl(),
                "error": "",
            }
    except urllib.error.HTTPError as exc:
        raw_bytes = exc.read(512 * 1024) if hasattr(exc, "read") else b""
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        return {
            "ok": False,
            "status_code": exc.code,
            "headers": {k.lower(): v for k, v in (exc.headers.items() if exc.headers else [])},
            "html": raw_bytes.decode("utf-8", errors="replace"),
            "html_bytes": len(raw_bytes),
            "response_time_ms": elapsed_ms,
            "redirect_chain": hops,
            "final_url": url,
            "error": f"HTTP {exc.code}",
        }
    except Exception as exc:
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        return {
            "ok": False,
            "status_code": 0,
            "headers": {},
            "html": "",
            "html_bytes": 0,
            "response_time_ms": elapsed_ms,
            "redirect_chain": hops,
            "final_url": url,
            "error": str(exc),
        }


def _fetch_django_ssr(path: str, base_url: str) -> dict[str, Any]:
    """Fetch initial HTML directly from Django SSR endpoint when external HTTP host is not bound locally."""
    client = DjangoTestClient(HTTP_HOST=urlsplit(base_url).netloc or "localhost")
    t0 = time.perf_counter()
    ssr_target = "/seo/ssr/" if path == "/" else f"/seo/ssr{path}"
    resp = client.get(ssr_target, follow=False)
    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    hops: list[dict[str, Any]] = []
    if resp.status_code in {301, 302, 307, 308}:
        hops.append({"from": path, "to": resp.get("Location", ""), "status": resp.status_code})
        resp = client.get(ssr_target, follow=True)
    raw = resp.content
    return {
        "ok": 200 <= resp.status_code < 400,
        "status_code": resp.status_code,
        "headers": {k.lower(): v for k, v in resp.headers.items()},
        "html": raw.decode("utf-8", errors="replace"),
        "html_bytes": len(raw),
        "response_time_ms": elapsed_ms,
        "redirect_chain": hops,
        "final_url": urljoin(base_url, path),
        "error": "",
    }


def _check_heading_hierarchy(headings: list[dict[str, str]]) -> bool:
    if not headings:
        return False
    levels = [int(h["tag"][1]) for h in headings]
    if levels[0] != 1:
        return False
    for prev, curr in zip(levels, levels[1:]):
        if curr - prev > 1:
            return False
    return True


def _text_shingles(text: str) -> set[str]:
    words = re.findall(r"[\w\u0600-\u06FF]+", text.lower())
    if len(words) < 3:
        return set(words)
    return {" ".join(words[i: i + 3]) for i in range(len(words) - 2)}


def _jaccard_similarity(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def _collect_audit_targets(scope: str, target_url: str, max_pages: int) -> list[dict[str, str]]:
    if scope == "single_url" and target_url:
        path = target_url if target_url.startswith("/") else (urlsplit(target_url).path or "/")
        ptype = "other"
        if path == "/":
            ptype = "home"
        elif path.startswith("/product/"):
            ptype = "product"
        elif path.startswith("/category/"):
            ptype = "category"
        elif path.startswith("/brand/"):
            ptype = "brand"
        elif path.startswith("/blog"):
            ptype = "article"
        elif path.startswith("/landing/"):
            ptype = "landing"
        elif path.startswith("/pages/") or path in {"/about", "/customer-care", "/affiliate-disclosure"}:
            ptype = "static"
        return [{"path": path, "page_type": ptype, "object_id": ""}]

    targets: list[dict[str, str]] = [
        {"path": "/", "page_type": "home", "object_id": "home"},
        {"path": "/category/all", "page_type": "category", "object_id": "all"},
        {"path": "/blog", "page_type": "article", "object_id": "blog-index"},
        {"path": "/about", "page_type": "static", "object_id": "about"},
        {"path": "/customer-care", "page_type": "static", "object_id": "customer-care"},
        {"path": "/affiliate-disclosure", "page_type": "static", "object_id": "affiliate-disclosure"},
    ]
    if scope in {"full_site", "categories"}:
        for cid, slug in Category.objects.filter(is_active=True).values_list("id", "slug"):
            targets.append({"path": f"/category/{slug}", "page_type": "category", "object_id": str(cid)})
    if scope in {"full_site", "brands"}:
        for bid, slug in Brand.objects.filter(is_active=True).values_list("id", "slug"):
            targets.append({"path": f"/brand/{slug}", "page_type": "brand", "object_id": str(bid)})
    if scope in {"full_site", "products"}:
        for pid, slug in Product.objects.filter(is_active=True).values_list("id", "slug"):
            targets.append({"path": f"/product/{slug}", "page_type": "product", "object_id": str(pid)})
    if scope in {"full_site", "articles"}:
        for aid, slug in BlogArticle.objects.filter(is_published=True).values_list("id", "slug"):
            targets.append({"path": f"/blog/{slug}", "page_type": "article", "object_id": str(aid)})
    if scope in {"full_site", "pages"}:
        for sp_id, slug, ptype in StaticPage.objects.filter(is_published=True).values_list("id", "slug", "page_type"):
            prefix = "/landing/" if ptype == StaticPage.PageType.LANDING else "/pages/"
            resolved_type = "landing" if ptype == StaticPage.PageType.LANDING else "static"
            targets.append({"path": f"{prefix}{slug}", "page_type": resolved_type, "object_id": str(sp_id)})
    return targets[:max_pages]


def _make_fingerprint(rule_code: str, affected_url: str) -> str:
    return hashlib.sha256(f"{rule_code}:{affected_url}".encode("utf-8")).hexdigest()


def _emit_issue(
    issues: list[dict[str, Any]],
    *,
    rule_code: str,
    title: str,
    issue_type: str,
    severity: str,
    affected_url: str,
    page_type: str,
    description: str,
    cause: str,
    seo_impact: str,
    suggested_fix: str,
    affected_components: list[str],
    evidence: dict[str, Any] | None = None,
) -> None:
    issues.append({
        "fingerprint": _make_fingerprint(rule_code, affected_url),
        "rule_code": rule_code,
        "title": title,
        "issue_type": issue_type,
        "severity": severity,
        "affected_url": affected_url,
        "page_type": page_type,
        "description": description,
        "cause": cause,
        "seo_impact": seo_impact,
        "suggested_fix": suggested_fix,
        "affected_components": affected_components,
        "evidence": evidence or {},
    })


def _sync_alerts_lifecycle(
    *,
    scan_run: SeoScanRun,
    detected_issues: list[dict[str, Any]],
    audited_urls: set[str],
    global_checks_ran: bool,
) -> tuple[int, int]:
    """Upsert new/seen alerts and mark resolved ONLY for rules that disappeared on re-scanned URLs."""
    now = timezone.now()
    seen_fingerprints: set[str] = set()
    new_count = 0
    resolved_count = 0

    for item in detected_issues:
        fp = item["fingerprint"]
        seen_fingerprints.add(fp)
        existing = SeoAlert.objects.filter(fingerprint=fp).exclude(status=SeoAlert.Status.RESOLVED).first()
        if existing:
            existing.last_seen_at = now
            existing.last_scan_run = scan_run
            existing.evidence = item["evidence"]
            existing.description = item["description"]
            existing.save(update_fields=["last_seen_at", "last_scan_run", "evidence", "description"])
        else:
            alert = SeoAlert.objects.create(
                fingerprint=fp,
                rule_code=item["rule_code"],
                title=item["title"],
                issue_type=item["issue_type"],
                severity=item["severity"],
                status=SeoAlert.Status.NEW,
                affected_url=item["affected_url"],
                page_type=item["page_type"],
                description=item["description"],
                cause=item["cause"],
                seo_impact=item["seo_impact"],
                suggested_fix=item["suggested_fix"],
                affected_components=item["affected_components"],
                evidence=item["evidence"],
                detected_at=now,
                last_seen_at=now,
                last_scan_run=scan_run,
            )
            new_count += 1
            notif_type = (
                "alert_critical" if alert.severity == SeoAlert.Severity.CRITICAL else "alert_new"
            )
            dispatch_seo_notification(
                title=alert.title,
                message=f"{alert.description} ({alert.affected_url})",
                notification_type=notif_type,
                severity=alert.severity,
                page_type=alert.page_type,
                status_snapshot=alert.status,
                alert=alert,
                scan_run=scan_run,
            )

    # Auto-resolve previously open alerts ONLY for URLs we actually re-scanned in this run
    open_statuses = [
        SeoAlert.Status.NEW,
        SeoAlert.Status.IN_PROGRESS,
        SeoAlert.Status.NEEDS_MANUAL_REVIEW,
    ]
    candidate_alerts = SeoAlert.objects.filter(status__in=open_statuses)
    for open_alert in candidate_alerts:
        is_global_rule = open_alert.affected_url in {"/sitemap.xml", "/robots.txt", "/"}
        should_check = (open_alert.affected_url in audited_urls) or (global_checks_ran and is_global_rule)
        if not should_check:
            continue
        if open_alert.fingerprint not in seen_fingerprints:
            open_alert.status = SeoAlert.Status.RESOLVED
            open_alert.resolved_at = now
            open_alert.resolved_by_scan = scan_run
            open_alert.resolution_note = f"تم التحقق من اختفاء المشكلة تلقائياً في الفحص #{scan_run.pk}."
            open_alert.save(update_fields=["status", "resolved_at", "resolved_by_scan", "resolution_note"])
            resolved_count += 1
            dispatch_seo_notification(
                title=f"تم حل المشكلة: {open_alert.title}",
                message=f"أكد الفحص #{scan_run.pk} اختفاء المشكلة في {open_alert.affected_url}.",
                notification_type="alert_resolved",
                severity="low",
                page_type=open_alert.page_type,
                status_snapshot=SeoAlert.Status.RESOLVED,
                alert=open_alert,
                scan_run=scan_run,
            )

    return new_count, resolved_count


def execute_seo_audit(
    *,
    scan_run: SeoScanRun,
    crawl_mode: str = "auto",
) -> SeoScanRun:
    """Run the 20-point SEO Audit Engine against real public HTML responses and catalog/affiliate rules."""
    cfg = SeoSettings.get_solo()
    base_url = (cfg.public_base_url or "https://rawnaq.sa").strip().rstrip("/")
    scan_run.status = SeoScanRun.Status.RUNNING
    scan_run.started_at = timezone.now()
    scan_run.save(update_fields=["status", "started_at"])

    targets = _collect_audit_targets(scan_run.target_scope, scan_run.target_url, cfg.max_pages_per_audit)
    base_host = urlsplit(base_url).netloc.lower()
    use_live_http = crawl_mode in {"http", "live_http"} or (
        crawl_mode == "auto" and not settings.DEBUG and base_host not in {"", "localhost", "127.0.0.1", "testserver"}
    )

    # Test connectivity once in auto mode to avoid burning timeouts across 100 URLs if offline
    fetch_backend = "live_http" if use_live_http else "django_ssr_client"
    if use_live_http and crawl_mode == "auto":
        probe = _fetch_live_http(f"{base_url}/", timeout=3)
        if probe["status_code"] == 0:
            fetch_backend = "django_ssr_client"

    issues: list[dict[str, Any]] = []
    parsed_pages: list[dict[str, Any]] = []
    internal_graph: dict[str, set[str]] = defaultdict(set)
    audited_urls: set[str] = set()
    title_index: dict[str, list[str]] = defaultdict(list)
    desc_index: dict[str, list[str]] = defaultdict(list)
    shingle_map: list[tuple[str, str, set[str]]] = []

    products_by_slug = {
        p.slug: p
        for p in Product.objects.filter(is_active=True).select_related("category", "brand").prefetch_related("images")
    }
    categories_by_slug = {c.slug: c for c in Category.objects.filter(is_active=True)}
    articles_by_slug = {a.slug: a for a in BlogArticle.objects.filter(is_published=True)}
    static_by_slug = {s.slug: s for s in StaticPage.objects.filter(is_published=True)}

    # Precompute active peer counts per category to avoid N+1 queries inside loop
    from django.db.models import Count
    category_product_counts = {
        row["category_id"]: row["total"]
        for row in Product.objects.filter(is_active=True).values("category_id").annotate(total=Count("id"))
    }

    crawl_delay_sec = max(0.0, float(cfg.crawl_request_delay_ms) / 1000.0)
    render_mode_summary = "ssr_initial_html"

    try:
        # Global Sitemap & Robots checks on full/home runs
        global_checks_ran = scan_run.target_scope == "full_site"
        sitemap_health = get_sitemap_health_summary(base_url_override=base_url)
        if global_checks_ran:
            if not sitemap_health["sitemap_ok"]:
                _emit_issue(
                    issues,
                    rule_code="sitemap_error",
                    title="وجود مشكلة في Sitemap الديناميكي",
                    issue_type="sitemaps",
                    severity=SeoAlert.Severity.CRITICAL,
                    affected_url="/sitemap.xml",
                    page_type="other",
                    description="ملف Sitemap معطّل أو لا يحتوي روابط صالحة أو فشل التحقق من بنية XML.",
                    cause=sitemap_health["xml_error"] or "تم تعطيل Sitemap في الإعدادات أو لا توجد صفحات قابلة للفهرسة.",
                    seo_impact="قد تتأخر محركات البحث في اكتشاف صفحات المنتجات والتصنيفات والمقالات الجديدة.",
                    suggested_fix="فعّل Sitemap الديناميكي في إعدادات SEO وتأكد من صلاحية /sitemap.xml.",
                    affected_components=["backend/seo/sitemaps.py", "backend/seo/public_views.py"],
                    evidence=sitemap_health,
                )
            if not sitemap_health["robots_ok"]:
                _emit_issue(
                    issues,
                    rule_code="robots_blocking_important_pages",
                    title="ملف Robots.txt يمنع فهرسة صفحات مهمة",
                    issue_type="indexing",
                    severity=SeoAlert.Severity.CRITICAL,
                    affected_url="/robots.txt",
                    page_type="other",
                    description="إعدادات Robots.txt الحالية تمنع الزحف إلى الموقع أو أقسام رئيسية مثل المنتجات والتصنيفات.",
                    cause="تفعيل منع الفهرسة العام أو وجود قاعدة Disallow على مسارات مهمة.",
                    seo_impact="يمنع محركات البحث من الزحف إلى صفحات المتجر وفهرستها.",
                    suggested_fix="تأكد من تفعيل السماح بالفهرسة وإزالة Disallow عن / و/product/ و/category/ و/blog/.",
                    affected_components=["backend/seo/sitemaps.py", "SeoSettings.site_indexing_enabled"],
                    evidence={"robots_txt": sitemap_health["robots_txt"]},
                )

        for idx, target in enumerate(targets):
            if idx > 0 and crawl_delay_sec > 0 and fetch_backend == "live_http":
                time.sleep(crawl_delay_sec)

            path = target["path"]
            page_type = target["page_type"]
            full_url = urljoin(f"{base_url}/", path.lstrip("/")) if path != "/" else f"{base_url}/"
            audited_urls.add(path)

            if fetch_backend == "live_http":
                resp = _fetch_live_http(full_url)
            else:
                resp = _fetch_django_ssr(path, base_url)

            status_code = resp["status_code"]
            headers = resp["headers"]
            html_body = resp["html"]
            redirect_chain = resp["redirect_chain"]
            redirect_hops = len(redirect_chain)
            x_robots = headers.get("x-robots-tag", "")

            parser = _SeoHtmlParser()
            parser.feed(html_body)

            title = re.sub(r"\s+", " ", "".join(parser.title_parts)).strip()
            meta_desc = parser.meta_description
            canonical = parser.canonical_url
            robots_meta = parser.robots_meta
            viewport_ok = "width=device-width" in parser.viewport_meta.lower()

            h1_texts = [h["text"] for h in parser.headings if h["tag"] == "h1" and h["text"]]
            h1_count = len(h1_texts)
            heading_valid = _check_heading_hierarchy(parser.headings)

            full_text = " ".join(parser.text_chunks)
            words = re.findall(r"[\w\u0600-\u06FF]+", full_text)
            word_count = len(words)
            content_hash = hashlib.sha256(" ".join(words).encode("utf-8")).hexdigest() if words else ""

            # Detect CSR-only empty initial HTML (CRITICAL SSR failure indicator)
            is_csr_empty = bool(status_code == 200 and not parser.app_root_inner_text and word_count < 15 and h1_count == 0)
            page_render_mode = "csr_shell_only" if is_csr_empty else "ssr_initial_html"
            if is_csr_empty:
                render_mode_summary = "csr_only_warning"

            # Structured data validation
            sd_report = validate_html_structured_data(html_body)
            has_breadcrumbs = parser.has_breadcrumb_nav or ("BreadcrumbList" in sd_report["types"])

            # Images alt check
            missing_alt_imgs = [im for im in parser.images if not im["has_alt_attr"] or not im["alt"]]

            # Links classification
            internal_links: list[str] = []
            affiliate_links: list[dict[str, str]] = []
            affiliate_missing_sponsored = 0
            for lnk in parser.links:
                href = lnk["href"]
                if not href or href.startswith("#") or href.startswith("mailto:") or href.startswith("tel:"):
                    continue
                parsed_href = urlsplit(href)
                if href.startswith("/go/"):
                    affiliate_links.append(lnk)
                    if "sponsored" not in lnk["rel"].split():
                        affiliate_missing_sponsored += 1
                elif not parsed_href.netloc or parsed_href.netloc.lower() == base_host:
                    norm_path = parsed_href.path or "/"
                    if norm_path != "/" and norm_path.endswith("/"):
                        norm_path = norm_path.rstrip("/")
                    internal_links.append(norm_path)
                    internal_graph[path].add(norm_path)
                elif any(tok in lnk["rel"].split() for tok in ("sponsored", "nofollow")):
                    affiliate_links.append(lnk)
                    if "sponsored" not in lnk["rel"].split():
                        affiliate_missing_sponsored += 1

            # Affiliate disclosure check
            has_disclosure = (
                "عمولة" in full_text
                or "affiliate" in full_text.lower()
                or "/affiliate-disclosure" in internal_links
            )

            # Canonical validation
            canonical_valid = True
            canonical_issue = ""
            if not canonical:
                canonical_valid = False
                canonical_issue = "وسم link rel=canonical مفقود."
            else:
                c_parts = urlsplit(canonical)
                if c_parts.scheme not in {"http", "https"} or not c_parts.netloc:
                    canonical_valid = False
                    canonical_issue = "رابط Canonical غير مطلق أو غير صالح."
                elif base_host and c_parts.netloc.lower() != base_host:
                    canonical_valid = False
                    canonical_issue = f"يشير Canonical إلى نطاق مختلف ({c_parts.netloc})."

            # Indexability calculation
            has_noindex = ("noindex" in robots_meta.lower()) or ("noindex" in x_robots.lower())
            is_indexable = bool(status_code == 200 and not has_noindex and canonical_valid and not is_csr_empty and cfg.site_indexing_enabled)

            # Thin content threshold by page type
            thin_threshold = 200 if page_type == "article" else (80 if page_type in {"product", "landing"} else 40)
            is_thin = bool(status_code == 200 and word_count < thin_threshold)

            # Check DB-backed entity completeness for accurate SEO Title / Meta Description / Affiliate Quality
            entity_missing_seo_title = False
            entity_missing_seo_desc = False
            entity_obj = None
            if page_type == "product":
                slug = path.split("/product/")[-1]
                entity_obj = products_by_slug.get(slug)
                if entity_obj:
                    entity_missing_seo_title = not bool((entity_obj.seo_title or "").strip())
                    entity_missing_seo_desc = not bool((entity_obj.seo_description or "").strip())
            elif page_type == "category" and path != "/category/all":
                slug = path.split("/category/")[-1]
                entity_obj = categories_by_slug.get(slug)
                if entity_obj:
                    entity_missing_seo_title = not bool((entity_obj.seo_title or "").strip())
                    entity_missing_seo_desc = not bool((entity_obj.seo_description or "").strip())
            elif page_type == "article" and path != "/blog":
                slug = path.split("/blog/")[-1]
                entity_obj = articles_by_slug.get(slug)
                if entity_obj:
                    entity_missing_seo_title = not bool((entity_obj.seo_title or "").strip())
                    entity_missing_seo_desc = not bool((entity_obj.seo_description or "").strip())
            elif page_type in {"static", "landing"} and path.startswith(("/pages/", "/landing/")):
                slug = path.split("/")[-1]
                entity_obj = static_by_slug.get(slug)
                if entity_obj:
                    entity_missing_seo_title = not bool((entity_obj.meta_title or "").strip())
                    entity_missing_seo_desc = not bool((entity_obj.meta_description or "").strip())

            # Emit Page-level Alerts
            if path == "/" and status_code in {0, 500, 502, 503, 504}:
                _emit_issue(
                    issues,
                    rule_code="site_unavailable",
                    title="الموقع غير متاح لمحركات البحث",
                    issue_type="indexing",
                    severity=SeoAlert.Severity.CRITICAL,
                    affected_url=path,
                    page_type=page_type,
                    description=f"فشل الوصول إلى الصفحة الرئيسية (حالة HTTP {status_code}).",
                    cause=resp["error"] or "انقطاع الخادم أو خطأ داخلي.",
                    seo_impact="توقف كامل للفهرسة وتراجع سريع في الترتيب.",
                    suggested_fix="تحقق من حالة الخادم وNginx وDjango وإعدادات النطاق العام.",
                    affected_components=["backend/config/urls.py", "frontend/nginx.conf"],
                    evidence={"http_status": status_code, "error": resp["error"]},
                )
            elif status_code >= 500:
                _emit_issue(
                    issues,
                    rule_code="important_page_http_500",
                    title="صفحة مهمة ترجع خطأ خادم HTTP 5xx",
                    issue_type="indexing",
                    severity=SeoAlert.Severity.CRITICAL,
                    affected_url=path,
                    page_type=page_type,
                    description=f"أرجعت الصفحة {path} رمز الحالة {status_code}.",
                    cause="استثناء برمجي أو فشل استعلام أثناء العرض.",
                    seo_impact="تؤدي أخطاء 5xx المتكررة إلى إسقاط الصفحة من فهرس Google.",
                    suggested_fix="راجع سجلات Django وأصلح سبب الخطأ ثم أعد الفحص.",
                    affected_components=["backend/seo/ssr_renderer.py"],
                    evidence={"http_status": status_code},
                )
            elif status_code == 404:
                _emit_issue(
                    issues,
                    rule_code="main_page_http_404",
                    title="صفحة مرجعية ترجع HTTP 404",
                    issue_type="indexing",
                    severity=SeoAlert.Severity.CRITICAL,
                    affected_url=path,
                    page_type=page_type,
                    description=f"الرابط {path} غير موجود ويعيد 404.",
                    cause="تغيّر المسار أو حذف العنصر دون تحويل 301 أو تحديث الروابط الداخلية.",
                    seo_impact="فقدان الفهرسة وإهدار ميزانية الزحف وتدهور تجربة الزوار.",
                    suggested_fix="استعد الصفحة أو أنشئ تحويلاً مناسباً وأزل الروابط المعطلة.",
                    affected_components=["frontend/src/router/index.js", "backend/seo/sitemaps.py"],
                    evidence={"http_status": 404},
                )

            if is_csr_empty:
                _emit_issue(
                    issues,
                    rule_code="ssr_empty_initial_html",
                    title="مشكلة في SSR تؤدي إلى عدم ظهور محتوى الصفحة في HTML الأولي",
                    issue_type="ssr",
                    severity=SeoAlert.Severity.CRITICAL,
                    affected_url=path,
                    page_type=page_type,
                    description="HTML الأولي قبل تنفيذ JavaScript شبه فارغ ولا يحتوي H1 أو محتوى دلالياً.",
                    cause="اعتماد الصفحة على Vue CSR فقط دون حقن SSR.",
                    seo_impact="قد تتعذر قراءة المحتوى أو تأخر فهرسته من قِبل الزواحف التي لا تنفذ JavaScript.",
                    suggested_fix="فعّل توجيه HTML العام عبر PublicSeoHtmlView أو خادم SSR.",
                    affected_components=["backend/seo/ssr_renderer.py", "frontend/nginx.conf"],
                    evidence={"word_count": word_count, "h1_count": h1_count},
                )

            if has_noindex and page_type in {"home", "product", "category", "brand", "article", "landing"} and cfg.site_indexing_enabled:
                _emit_issue(
                    issues,
                    rule_code="unintended_noindex_important_page",
                    title="صفحة مهمة تحتوي على noindex بشكل غير مقصود",
                    issue_type="indexing",
                    severity=SeoAlert.Severity.CRITICAL,
                    affected_url=path,
                    page_type=page_type,
                    description=f"تم رصد توجيه noindex على الصفحة {path}.",
                    cause=f"robots='{robots_meta}' / X-Robots-Tag='{x_robots}'",
                    seo_impact="يمنع الصفحة كلياً من الظهور في نتائج البحث.",
                    suggested_fix="أزل noindex واجعل التوجيه 'index, follow' للصفحات القابلة للفهرسة.",
                    affected_components=["backend/seo/metadata_builder.py"],
                    evidence={"robots_meta": robots_meta, "x_robots_tag": x_robots},
                )

            if status_code == 200 and not canonical_valid:
                _emit_issue(
                    issues,
                    rule_code="invalid_canonical_domain_or_target",
                    title="مشكلة في رابط Canonical",
                    issue_type="indexing",
                    severity=SeoAlert.Severity.CRITICAL,
                    affected_url=path,
                    page_type=page_type,
                    description=canonical_issue or "وسم Canonical غير صالح أو يشير لنطاق مختلف.",
                    cause="إعداد Canonical مفقود أو يشير إلى نطاق خارجي.",
                    seo_impact="تشتت إشارات الفهرسة واحتمال استبعاد الصفحة من نتائج البحث.",
                    suggested_fix="اضبط canonical_url ليطابق الرابط الأساسي الرسمي للصفحة على نفس النطاق.",
                    affected_components=["backend/seo/metadata_builder.py"],
                    evidence={"canonical_url": canonical, "expected_host": base_host},
                )

            if status_code == 200 and (not title or entity_missing_seo_title):
                _emit_issue(
                    issues,
                    rule_code="missing_seo_title",
                    title="صفحة بدون SEO Title مخصص",
                    issue_type="metadata",
                    severity=SeoAlert.Severity.HIGH,
                    affected_url=path,
                    page_type=page_type,
                    description=f"الصفحة {path} تفتقر إلى عنوان SEO مخصص ومُحسّن.",
                    cause="حقل seo_title / meta_title فارغ في قاعدة البيانات أو وسم <title> مفقود.",
                    seo_impact="تراجع وضوح موضوع الصفحة في نتائج البحث وانخفاض نسبة النقر (CTR).",
                    suggested_fix="أضف عنوان SEO فريداً بطول 45–60 حرفاً يصف المنتج أو القسم بدقة.",
                    affected_components=["SEO Dashboard > Products/Categories/Articles SEO"],
                    evidence={"html_title": title, "entity_missing_seo_title": entity_missing_seo_title},
                )
            elif status_code == 200 and (len(title) < 25 or len(title) > 65):
                _emit_issue(
                    issues,
                    rule_code="suboptimal_title_length",
                    title="طول عنوان الصفحة غير مناسب للمعاينة",
                    issue_type="metadata",
                    severity=SeoAlert.Severity.MEDIUM,
                    affected_url=path,
                    page_type=page_type,
                    description=f"طول عنوان الصفحة الحالية {len(title)} حرفاً (المثالي 30–60 حرفاً).",
                    cause="العنوان قصير جداً أو طويل وسيُقتطع في نتائج Google.",
                    seo_impact="تأثير سلبي على وضوح العنوان ومعدل النقر.",
                    suggested_fix="عدّل عنوان SEO ليكون بين 30 و60 حرفاً.",
                    affected_components=["backend/seo/metadata_builder.py"],
                    evidence={"title": title, "length": len(title)},
                )

            if status_code == 200 and (not meta_desc or entity_missing_seo_desc):
                _emit_issue(
                    issues,
                    rule_code="missing_meta_description",
                    title="صفحة بدون Meta Description",
                    issue_type="metadata",
                    severity=SeoAlert.Severity.HIGH,
                    affected_url=path,
                    page_type=page_type,
                    description=f"الصفحة {path} لا تحتوي على وصف Meta Description مخصص.",
                    cause="حقل seo_description / meta_description فارغ.",
                    seo_impact="ستضطر محركات البحث لاقتطاع نص عشوائي من الصفحة في نتائج البحث.",
                    suggested_fix="اكتب وصفاً موجزاً ودقيقاً بطول 110–155 حرفاً يعكس المحتوى الفعلي.",
                    affected_components=["SEO Dashboard > Recommendations / Entity Editor"],
                    evidence={"meta_description_length": len(meta_desc)},
                )
            elif status_code == 200 and len(meta_desc) < 70:
                _emit_issue(
                    issues,
                    rule_code="low_quality_meta_description",
                    title="وصف الصفحة قصير أو غير كافٍ",
                    issue_type="metadata",
                    severity=SeoAlert.Severity.MEDIUM,
                    affected_url=path,
                    page_type=page_type,
                    description=f"طول الوصف ({len(meta_desc)} حرفاً) أقل من الحد المفيد للباحثين.",
                    cause="وصف مقتضب لا يوضح المزايا أو سبب مقارنة العرض.",
                    seo_impact="انخفاض جاذبية النتيجة في محركات البحث.",
                    suggested_fix="وسّع الوصف ليصبح بين 110 و155 حرفاً بمعلومات حقيقية ومفيدة.",
                    affected_components=["backend/seo/metadata_builder.py"],
                    evidence={"length": len(meta_desc)},
                )

            if status_code == 200 and h1_count != 1:
                _emit_issue(
                    issues,
                    rule_code="missing_h1" if h1_count == 0 else "multiple_h1",
                    title="صفحة بدون عنوان رئيسي H1" if h1_count == 0 else "تعدد وسوم H1 في الصفحة",
                    issue_type="content",
                    severity=SeoAlert.Severity.HIGH if h1_count == 0 else SeoAlert.Severity.MEDIUM,
                    affected_url=path,
                    page_type=page_type,
                    description=f"تم رصد {h1_count} وسم H1 في الصفحة {path}.",
                    cause="غياب وسم H1 أو تكراره في القالب.",
                    seo_impact="إضعاف فهم محركات البحث للموضوع الرئيسي للصفحة.",
                    suggested_fix="احرص على وجود وسم H1 واحد فقط يعبر بدقة عن عنوان الصفحة.",
                    affected_components=["backend/seo/ssr_renderer.py", "frontend/src/views/"],
                    evidence={"h1_count": h1_count, "h1_texts": h1_texts},
                )
            elif status_code == 200 and not heading_valid:
                _emit_issue(
                    issues,
                    rule_code="weak_heading_hierarchy",
                    title="ضعف تنظيم العناوين H1 وH2 وH3",
                    issue_type="content",
                    severity=SeoAlert.Severity.MEDIUM,
                    affected_url=path,
                    page_type=page_type,
                    description="يوجد قفز غير متدرج في مستويات العناوين أو بداية بغير H1.",
                    cause="انتقال مباشر مثل H1 إلى H3 دون H2.",
                    seo_impact="إضعاف قابلية القراءة وبنية المحتوى لمحركات البحث وقارئات الشاشة.",
                    suggested_fix="رتّب العناوين بتسلسل منطقي: H1 ثم H2 ثم H3.",
                    affected_components=["frontend/src/views/", "backend/seo/ssr_renderer.py"],
                    evidence={"headings": parser.headings[:15]},
                )

            if status_code == 200 and missing_alt_imgs:
                _emit_issue(
                    issues,
                    rule_code="images_missing_alt",
                    title="صور بدون نص بديل Alt Text",
                    issue_type="media",
                    severity=SeoAlert.Severity.HIGH,
                    affected_url=path,
                    page_type=page_type,
                    description=f"توجد {len(missing_alt_imgs)} صورة دون سمة alt وصفية.",
                    cause="حقل alt_text أو primary_image_alt غير معبأ للصور.",
                    seo_impact="فقدان الظهور في بحث الصور وتراجع إمكانية الوصول (Accessibility).",
                    suggested_fix="أضف نصاً بديلاً وصفياً دقيقاً لكل صورة منتج أو مقال.",
                    affected_components=["catalog.ProductImage.alt_text", "catalog.Product.primary_image_alt"],
                    evidence={"missing_count": len(missing_alt_imgs), "samples": [m["src"] for m in missing_alt_imgs[:5]]},
                )

            if status_code == 200 and not sd_report["valid"]:
                _emit_issue(
                    issues,
                    rule_code="invalid_structured_data",
                    title="أخطاء في البيانات المنظمة Structured Data",
                    issue_type="structured_data",
                    severity=SeoAlert.Severity.HIGH,
                    affected_url=path,
                    page_type=page_type,
                    description="； ".join(sd_report["errors"][:3]) or "مخطط JSON-LD غير صالح.",
                    cause="نقص حقول Schema.org المطلوبة أو صيغة JSON غير صالحة.",
                    seo_impact="عدم أهلية الصفحة للنتائج المنسقة (Rich Results).",
                    suggested_fix="راجع مدقق البيانات المنظمة وأكمل الحقول المطلوبة دون بيانات وهمية.",
                    affected_components=["backend/seo/metadata_builder.py", "frontend/src/views/ProductView.vue"],
                    evidence={"errors": sd_report["errors"]},
                )

            if redirect_hops >= 2:
                _emit_issue(
                    issues,
                    rule_code="redirect_chain",
                    title="سلسلة تحويلات طويلة (Redirect Chain)",
                    issue_type="links",
                    severity=SeoAlert.Severity.HIGH,
                    affected_url=path,
                    page_type=page_type,
                    description=f"الرابط يمر عبر {redirect_hops} تحويلات متتالية.",
                    cause="وجود تحويلات متسلسلة بدلاً من التوجيه المباشر.",
                    seo_impact="بطء التحميل وإهدار ميزانية الزحف وفقدان جزء من قوة الروابط.",
                    suggested_fix="وجه الرابط مباشرةً إلى الوجهة النهائية عبر تحويل 301 واحد.",
                    affected_components=["frontend/nginx.conf", "backend/config/urls.py"],
                    evidence={"redirect_chain": redirect_chain},
                )

            if status_code == 200 and affiliate_missing_sponsored > 0:
                _emit_issue(
                    issues,
                    rule_code="affiliate_link_missing_sponsored",
                    title='روابط Affiliate لا تحتوي على rel="sponsored"',
                    issue_type="affiliate",
                    severity=SeoAlert.Severity.HIGH,
                    affected_url=path,
                    page_type=page_type,
                    description=f"تم رصد {affiliate_missing_sponsored} رابط إحالة بدون وسم rel='sponsored'.",
                    cause="نقص سمة rel='nofollow sponsored noopener' في وسم الرابط <a>.",
                    seo_impact="مخالفة إرشادات Google لروابط الإعلانات والعمولة.",
                    suggested_fix='أضف rel="nofollow sponsored noopener" إلى جميع روابط المتاجر الشريكة.',
                    affected_components=["frontend/src/components/affiliate/OfferCard.vue", "backend/seo/ssr_renderer.py"],
                    evidence={"missing_sponsored_count": affiliate_missing_sponsored},
                )

            if status_code == 200 and (affiliate_links or page_type == "product") and not has_disclosure and cfg.affiliate_disclosure_required:
                _emit_issue(
                    issues,
                    rule_code="missing_affiliate_disclosure",
                    title="عدم وجود إفصاح واضح عن التسويق بالعمولة",
                    issue_type="affiliate",
                    severity=SeoAlert.Severity.HIGH,
                    affected_url=path,
                    page_type=page_type,
                    description=f"الصفحة {path} تعرض عروضاً أو روابط إحالة دون إفصاح واضح عن العمولة.",
                    cause="غياب نص الإفصاح أو رابط صفحة الإفصاح داخل الصفحة.",
                    seo_impact="يؤثر سلباً على ثقة المستخدم والالتزام بمعايير الشفافية وجودة التقييم.",
                    suggested_fix="أظهر نص الإفصاح عن العمولة ورابط /affiliate-disclosure بوضوح قرب العروض.",
                    affected_components=["frontend/src/components/affiliate/ProductOffers.vue", "backend/seo/ssr_renderer.py"],
                )

            if is_thin:
                _emit_issue(
                    issues,
                    rule_code="thin_content",
                    title="صفحة بمحتوى ضعيف (Thin Content)",
                    issue_type="content",
                    severity=SeoAlert.Severity.HIGH if page_type in {"product", "article"} else SeoAlert.Severity.MEDIUM,
                    affected_url=path,
                    page_type=page_type,
                    description=f"يحتوي المحتوى النصي على {word_count} كلمة فقط (أقل من الحد الموصى به {thin_threshold}).",
                    cause="غياب وصف تحريري مفصل أو دليل استخدام ومزايا وعيوب.",
                    seo_impact="تصنيف الصفحة كقيمة مضافة منخفضة وتراجع فرص تصدرها.",
                    suggested_fix="أضف نظرة عامة أصلية، المميزات والعيوب، لمن يناسب المنتج، ونصائح الشراء.",
                    affected_components=["Product.description", "Product.affiliate_content"],
                    evidence={"word_count": word_count, "threshold": thin_threshold},
                )

            if status_code == 200 and not has_breadcrumbs and page_type in {"product", "category", "brand", "article"}:
                _emit_issue(
                    issues,
                    rule_code="missing_breadcrumbs",
                    title="عدم وجود Breadcrumbs في الصفحة",
                    issue_type="navigation",
                    severity=SeoAlert.Severity.MEDIUM,
                    affected_url=path,
                    page_type=page_type,
                    description="الصفحة تفتقر إلى مسار التنقل Breadcrumbs أو مخطط BreadcrumbList.",
                    cause="غياب عنصر التنقل الهرمي أو بياناته المنظمة.",
                    seo_impact="ضعف الترابط الهرمي وفهم بنية الموقع في نتائج البحث.",
                    suggested_fix="أضف Breadcrumbs مرئي ومخطط BreadcrumbList JSON-LD.",
                    affected_components=["backend/seo/metadata_builder.py", "frontend/src/views/"],
                )

            if status_code == 200 and len(set(internal_links)) < 3 and page_type in {"product", "category", "article"}:
                _emit_issue(
                    issues,
                    rule_code="low_internal_links",
                    title="عدم وجود روابط داخلية كافية",
                    issue_type="links",
                    severity=SeoAlert.Severity.MEDIUM,
                    affected_url=path,
                    page_type=page_type,
                    description=f"ترتبط الصفحة بـ {len(set(internal_links))} رابط داخلي فريد فقط.",
                    cause="نقص ربط المنتجات البديلة أو الأقسام أو المقالات المساندة.",
                    seo_impact="ضعف توزيع قوة الصفحات واكتشاف المحتوى ذي الصلة.",
                    suggested_fix="اربط الصفحة بمنتجات مشابهة أو تصنيفات أو مقالات إرشادية ذات صلة.",
                    affected_components=["frontend/src/views/ProductView.vue", "backend/seo/ssr_renderer.py"],
                    evidence={"unique_internal_links": len(set(internal_links))},
                )

            if status_code == 200 and not viewport_ok:
                _emit_issue(
                    issues,
                    rule_code="mobile_viewport_missing",
                    title="نقص إعدادات التوافق مع الجوال",
                    issue_type="mobile",
                    severity=SeoAlert.Severity.HIGH,
                    affected_url=path,
                    page_type=page_type,
                    description="وسم meta viewport غير موجود أو لا يضبط width=device-width.",
                    cause="إعداد <head> يفتقر لوسم التوافق مع الجوال.",
                    seo_impact="تراجع كبير في تجربة الجوال وفهرسة Mobile-First.",
                    suggested_fix='أضف <meta name="viewport" content="width=device-width, initial-scale=1.0" />.',
                    affected_components=["frontend/index.html", "backend/seo/ssr_renderer.py"],
                )

            if resp["response_time_ms"] > 1500:
                _emit_issue(
                    issues,
                    rule_code="slow_server_response",
                    title="بطء زمن استجابة الصفحة",
                    issue_type="performance",
                    severity=SeoAlert.Severity.HIGH if resp["response_time_ms"] > 3000 else SeoAlert.Severity.MEDIUM,
                    affected_url=path,
                    page_type=page_type,
                    description=f"استغرقت استجابة الخادم {resp['response_time_ms']} مللي ثانية.",
                    cause="استعلامات غير مخبأة أو حمولة معالجة مرتفعة.",
                    seo_impact="تأثر سلبي على Core Web Vitals وتجربة الزائر.",
                    suggested_fix="استخدم select_related/prefetch_related والتخزين المؤقت Redis.",
                    affected_components=["backend/catalog/selectors.py", "backend/seo/ssr_renderer.py"],
                    evidence={"response_time_ms": resp["response_time_ms"]},
                )

            # Domain-specific checks (Product affiliate quality, Category description, CWV)
            if page_type == "product" and entity_obj is not None:
                editorial = entity_obj.affiliate_content or {}
                has_unique_editorial = bool(
                    editorial.get("overview")
                    and (editorial.get("pros") or editorial.get("cons"))
                    and (editorial.get("buying_advice") or editorial.get("who_should_buy"))
                )
                if not has_unique_editorial:
                    _emit_issue(
                        issues,
                        rule_code="affiliate_missing_unique_content",
                        title="نقص المحتوى التحريري المضاف لصفحة المنتج",
                        issue_type="affiliate",
                        severity=SeoAlert.Severity.HIGH,
                        affected_url=path,
                        page_type=page_type,
                        description="صفحة المنتج تفتقر إلى عناصر القيمة الإضافية (نظرة عامة، مميزات وعيوب، لمن يناسب، نصائح الشراء).",
                        cause="حقول affiliate_content غير مكتملة.",
                        seo_impact="تبدو الصفحة كبطاقة منتج سطحية لا تقدم قيمة مقارنة حقيقية.",
                        suggested_fix="أكمل أقسام المحتوى التحريري للمنتج من محرر SEO المنتجات.",
                        affected_components=["catalog.Product.affiliate_content"],
                    )
                if not entity_obj.brand_id or not (entity_obj.sku or entity_obj.barcode) or not entity_obj.attributes:
                    _emit_issue(
                        issues,
                        rule_code="incomplete_product_metadata",
                        title="نقص البيانات الوصفية لمنتج مهم",
                        issue_type="metadata",
                        severity=SeoAlert.Severity.MEDIUM,
                        affected_url=path,
                        page_type=page_type,
                        description="المنتج يفتقر إلى العلامة التجارية أو SKU/Barcode أو الخصائص التفصيلية.",
                        cause="حقول brand / barcode / attributes غير مكتملة.",
                        seo_impact="يقلل دقة Schema.org Product ووضوح المواصفات للمشتري.",
                        suggested_fix="أكمل العلامة التجارية والمعرّف التجاري والمواصفات من محرر الكتالوج.",
                        affected_components=["catalog.Product"],
                    )
                peer_count = max(0, category_product_counts.get(entity_obj.category_id, 1) - 1)
                if peer_count == 0:
                    _emit_issue(
                        issues,
                        rule_code="missing_related_products",
                        title="عدم وجود منتجات بديلة أو مرتبطة في نفس القسم",
                        issue_type="affiliate",
                        severity=SeoAlert.Severity.MEDIUM,
                        affected_url=path,
                        page_type=page_type,
                        description="لا توجد منتجات بديلة نشطة في نفس القسم لعرضها للمقارنة.",
                        cause="القسم يحتوي على منتج واحد فقط.",
                        seo_impact="فقدان فرص المقارنة الداخلية وتقليل وقت التصفح.",
                        suggested_fix="أضف منتجات بديلة أو اربط بدائل معتمدة في affiliate_content.alternative_product_slugs.",
                        affected_components=["frontend/src/views/ProductView.vue"],
                    )

                offers = list(ProductOffer.objects.filter(product=entity_obj, is_active=True, store__is_active=True).select_related("store"))
                if offers:
                    now_dt = timezone.now()
                    stale_offers = [o for o in offers if o.is_stale(now=now_dt)]
                    unsafe_offers = [o for o in offers if safe_offer_destination(o) is None]
                    if unsafe_offers:
                        _emit_issue(
                            issues,
                            rule_code="affiliate_invalid_offer_destination",
                            title="رابط إحالة غير صالح أو خارج النطاقات الموثوقة",
                            issue_type="affiliate",
                            severity=SeoAlert.Severity.HIGH,
                            affected_url=path,
                            page_type=page_type,
                            description=f"يحتوي المنتج على {len(unsafe_offers)} عرضاً بوجهة غير صالحة.",
                            cause="نطاق affiliate_url لا يطابق trusted_hosts أو لا يستخدم HTTPS.",
                            seo_impact="فشل التحويل /go/ وإرجاع 410 للزوار.",
                            suggested_fix="حدّث رابط العرض أو النطاقات الموثوقة في إدارة التسويق بالعمولة.",
                            affected_components=["affiliate.ProductOffer", "affiliate.services.safe_offer_destination"],
                        )
                    if stale_offers and len(stale_offers) == len(offers):
                        _emit_issue(
                            issues,
                            rule_code="affiliate_stale_pricing_warning",
                            title="بيانات أسعار وتوفر العروض قديمة",
                            issue_type="affiliate",
                            severity=SeoAlert.Severity.HIGH,
                            affected_url=path,
                            page_type=page_type,
                            description="جميع عروض هذا المنتج تجاوزت مدة الحداثة المحددة للمتجر.",
                            cause="عدم مزامنة التغذية أو تحديث الأسعار مؤخراً.",
                            seo_impact="يُحظر عرض الأسعار القديمة على أنها حديثة ويمتنع /go/ عن التحويل.",
                            suggested_fix="قم بمزامنة مصدر التغذية أو تحديث العروض من لوحة الأفلييت.",
                            affected_components=["affiliate.ProductOffer.last_synced_at"],
                        )

            if page_type == "category" and entity_obj is not None:
                if len((entity_obj.description or "").strip()) < 30:
                    _emit_issue(
                        issues,
                        rule_code="missing_useful_category_description",
                        title="عدم وجود وصف مفيد للتصنيف",
                        issue_type="content",
                        severity=SeoAlert.Severity.MEDIUM,
                        affected_url=path,
                        page_type=page_type,
                        description=f"التصنيف '{entity_obj.name}' لا يحتوي وصفاً إرشادياً مفيداً للزائر ومحركات البحث.",
                        cause="حقل Category.description فارغ أو قصير جداً.",
                        seo_impact="ضعف تميز صفحة التصنيف وتنافسيتها على الكلمات المفتاحية الفئوية.",
                        suggested_fix="أضف وصفاً مفيداً يوضح معايير اختيار المنتجات في هذا القسم.",
                        affected_components=["catalog.Category.description"],
                    )

            # Real CWV degradation alert ONLY if genuine PSI/CrUX measurement exists
            latest_cwv = CoreWebVitalsRecord.objects.filter(url=full_url).order_by("-measured_at").first()
            if latest_cwv and latest_cwv.status == CoreWebVitalsRecord.VitalStatus.POOR:
                _emit_issue(
                    issues,
                    rule_code="cwv_degradation",
                    title="تدهور كبير في مؤشرات Core Web Vitals",
                    issue_type="performance",
                    severity=SeoAlert.Severity.HIGH,
                    affected_url=path,
                    page_type=page_type,
                    description=f"أظهرت قياسات {latest_cwv.get_data_source_display()} تدهوراً في الأداء (LCP={latest_cwv.lcp_ms}ms, INP={latest_cwv.inp_ms}ms, CLS={latest_cwv.cls}).",
                    cause="تجاوز حدود Google الموصى بها (LCP<=2500ms, INP<=200ms, CLS<=0.1).",
                    seo_impact="تراجع تجربة الصفحة وإشارات Core Web Vitals في الترتيب.",
                    suggested_fix="عالج أكبر عنصر مرئي، قلل حجم JavaScript، وثبّت أبعاد الصور.",
                    affected_components=["frontend/vite.config.js", "frontend/src/"],
                    evidence={"data_source": latest_cwv.data_source, "lcp_ms": latest_cwv.lcp_ms, "inp_ms": latest_cwv.inp_ms, "cls": latest_cwv.cls},
                )

            # Store for cross-page duplicate checks
            if status_code == 200:
                if title:
                    title_index[title.lower()].append(path)
                if meta_desc:
                    desc_index[meta_desc.lower()].append(path)
                if words:
                    shingle_map.append((path, page_type, _text_shingles(full_text)))

            parsed_pages.append({
                "path": path,
                "full_url": full_url,
                "page_type": page_type,
                "object_id": target["object_id"],
                "status_code": status_code,
                "redirect_chain": redirect_chain,
                "redirect_hops": redirect_hops,
                "response_time_ms": resp["response_time_ms"],
                "html_bytes": resp["html_bytes"],
                "render_mode": page_render_mode,
                "title": title[:300],
                "title_length": len(title),
                "meta_description": meta_desc,
                "meta_description_length": len(meta_desc),
                "canonical_url": canonical[:700],
                "canonical_valid": canonical_valid,
                "canonical_issue": canonical_issue[:255],
                "robots_meta": robots_meta[:120],
                "x_robots_tag": x_robots[:120],
                "is_indexable": is_indexable,
                "h1_count": h1_count,
                "h1_texts": h1_texts,
                "heading_hierarchy_valid": heading_valid,
                "heading_outline": parser.headings[:30],
                "word_count": word_count,
                "content_hash": content_hash,
                "is_thin_content": is_thin,
                "is_duplicate_content": False,
                "images_total": len(parser.images),
                "images_missing_alt": len(missing_alt_imgs),
                "large_images_count": 0,
                "internal_links_count": len(set(internal_links)),
                "broken_links_count": 0,
                "broken_links": [],
                "affiliate_links_count": len(affiliate_links),
                "affiliate_links_missing_sponsored": affiliate_missing_sponsored,
                "has_affiliate_disclosure": has_disclosure,
                "has_breadcrumbs": has_breadcrumbs,
                "structured_data_valid": sd_report["valid"],
                "structured_data_types": sd_report["types"],
                "structured_data_errors": sd_report["errors"],
                "mobile_viewport_ok": viewport_ok,
                "audit_limitations": (
                    ["تم الفحص على HTML الأولي فقط؛ لم يُفعّل فحص CSR عبر المتصفح."]
                    if not cfg.enable_playwright_csr_audit
                    else []
                ),
            })

        # Cross-page check 1: Duplicate Titles & Meta Descriptions
        for dup_title, urls in title_index.items():
            if len(urls) > 1:
                for u in urls:
                    _emit_issue(
                        issues,
                        rule_code="duplicate_title",
                        title="عنوان صفحة مكرر (Duplicate Title)",
                        issue_type="metadata",
                        severity=SeoAlert.Severity.HIGH,
                        affected_url=u,
                        page_type="other",
                        description=f"العنوان '{dup_title[:80]}' مكرر في {len(urls)} صفحات.",
                        cause="استخدام نفس العنوان الافتراضي أو عدم تخصيص seo_title.",
                        seo_impact="تنافس الصفحات داخلياً (Keyword Cannibalization) وضعف التمييز.",
                        suggested_fix="خصّص عنواناً فريداً لكل صفحة يتضمن الفئة أو الميزة الفريدة.",
                        affected_components=["SEO Dashboard > Recommendations"],
                        evidence={"duplicate_urls": urls[:10]},
                    )

        for dup_desc, urls in desc_index.items():
            if len(urls) > 1:
                for u in urls:
                    _emit_issue(
                        issues,
                        rule_code="duplicate_description",
                        title="وصف Meta Description مكرر",
                        issue_type="metadata",
                        severity=SeoAlert.Severity.HIGH,
                        affected_url=u,
                        page_type="other",
                        description=f"يتطابق وصف Meta Description مع {len(urls) - 1} صفحات أخرى.",
                        cause="نسخ الوصف نفسه أو غياب التخصيص.",
                        seo_impact="تراجع تميز مقتطف البحث وانخفاض جودة الفهرسة.",
                        suggested_fix="اكتب وصفاً مستقلاً لكل صفحة بناءً على خصائصها الحقيقية.",
                        affected_components=["SEO Dashboard > Recommendations"],
                        evidence={"duplicate_urls": urls[:10]},
                    )

        # Cross-page check 2: Content similarity indicator (NEVER claims definitive plagiarism!)
        duplicate_paths: set[str] = set()
        for i in range(len(shingle_map)):
            path_a, type_a, set_a = shingle_map[i]
            if len(set_a) < 12:
                continue
            for j in range(i + 1, len(shingle_map)):
                path_b, type_b, set_b = shingle_map[j]
                if len(set_b) < 12:
                    continue
                sim = _jaccard_similarity(set_a, set_b)
                if sim >= 0.78:
                    duplicate_paths.add(path_a)
                    duplicate_paths.add(path_b)
                    _emit_issue(
                        issues,
                        rule_code="affiliate_potential_duplicate_copy",
                        title="تشابه محتوى مرتفع يتطلب مراجعة يدوية",
                        issue_type="content",
                        severity=SeoAlert.Severity.HIGH,
                        affected_url=path_a,
                        page_type=type_a,
                        description=f"أظهر مؤشر التشابه النصي تقارباً بنسبة {int(sim * 100)}% مع {path_b} (مؤشر للمراجعة اليدوية وليس إثباتاً قطعياً للنسخ).",
                        cause="نصوص متقاربة أو أوصاف عامة متشابهة بين صفحتين.",
                        seo_impact="احتمال تداخل الفهرسة أو تقييم الصفحات كمحتوى مكرر.",
                        suggested_fix="راجع المحتوى التحريري وأضف قيمة فريدة مخصصة لكل صفحة.",
                        affected_components=["Product.description", "Product.affiliate_content"],
                        evidence={"similar_url": path_b, "similarity_ratio": round(sim, 3)},
                    )

        # Cross-page check 3: Broken internal links & Orphan important pages (only on full_site)
        status_by_path = {p["path"]: p["status_code"] for p in parsed_pages}
        if global_checks_ran:
            # BFS reachability from '/'
            reachable: set[str] = set()
            queue: deque[str] = deque(["/"])
            while queue:
                curr = queue.popleft()
                if curr in reachable:
                    continue
                reachable.add(curr)
                for nxt in internal_graph.get(curr, ()):
                    if nxt not in reachable:
                        queue.append(nxt)
            for p_row in parsed_pages:
                p_path = p_row["path"]
                if p_row["page_type"] in {"product", "category", "article"} and p_path not in reachable:
                    _emit_issue(
                        issues,
                        rule_code="orphan_important_page",
                        title="صفحة مهمة غير قابلة للوصول عبر الروابط الداخلية",
                        issue_type="links",
                        severity=SeoAlert.Severity.CRITICAL,
                        affected_url=p_path,
                        page_type=p_row["page_type"],
                        description=f"الصفحة {p_path} معزولة ولا توجد روابط داخلية تصل إليها انطلاقاً من الرئيسية أو التصنيفات.",
                        cause="عدم إدراج الصفحة في القوائم أو شبكات المنتجات والتصنيفات.",
                        seo_impact="صعوبة اكتشاف الصفحة وفهرستها وضعف ترتيبها.",
                        suggested_fix="اربط الصفحة من صفحة القسم الرئيسية أو القوائم أو المقالات ذات الصلة.",
                        affected_components=["frontend/src/views/HomeView.vue", "backend/seo/ssr_renderer.py"],
                    )

        # Check broken internal links on each parsed page against known statuses (or probe unknown links on small batches)
        for p_row in parsed_pages:
            broken: list[dict[str, Any]] = []
            for target_link in list(internal_graph.get(p_row["path"], ()))[:20]:
                st = status_by_path.get(target_link)
                if st is None and not target_link.startswith(("/api/", "/go/", "/media/", "/assets/", "/dashboard")):
                    probe_res = _fetch_live_http(urljoin(f"{base_url}/", target_link.lstrip("/")), timeout=5) if fetch_backend == "live_http" else _fetch_django_ssr(target_link, base_url)
                    st = probe_res["status_code"]
                    status_by_path[target_link] = st
                if st is not None and st >= 400:
                    broken.append({"url": target_link, "status": st})
            p_row["broken_links"] = broken
            p_row["broken_links_count"] = len(broken)
            if broken:
                _emit_issue(
                    issues,
                    rule_code="broken_internal_links",
                    title="وجود روابط داخلية معطلة",
                    issue_type="links",
                    severity=SeoAlert.Severity.HIGH,
                    affected_url=p_row["path"],
                    page_type=p_row["page_type"],
                    description=f"تحتوي الصفحة على {len(broken)} رابطاً داخلياً يعيد خطأ (4xx/5xx).",
                    cause="إشارة إلى مسار محذوف أو slug غير صحيح.",
                    seo_impact="تجربة مستخدم سيئة وهدر ميزانية الزحف.",
                    suggested_fix="صحّح الروابط المعطلة أو أزل الإشارات للمسارات غير الموجودة.",
                    affected_components=["Content / Navigation links"],
                    evidence={"broken_links": broken},
                )

        # Count issues per page for per-page score & persist SeoPageAuditResult
        issues_by_url: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for iss in issues:
            issues_by_url[iss["affected_url"]].append(iss)

        severity_penalty = {"critical": 25, "high": 12, "medium": 5, "low": 2}
        page_objects: list[SeoPageAuditResult] = []
        indexable_pages_count = 0
        for p_row in parsed_pages:
            p_issues = issues_by_url.get(p_row["path"], [])
            penalty = sum(severity_penalty.get(i["severity"], 0) for i in p_issues)
            score = max(0, 100 - penalty)
            if p_row["is_indexable"]:
                indexable_pages_count += 1
            page_objects.append(
                SeoPageAuditResult(
                    scan_run=scan_run,
                    url_path=p_row["path"],
                    full_url=p_row["full_url"],
                    page_type=p_row["page_type"],
                    object_id=p_row["object_id"],
                    http_status=p_row["status_code"],
                    redirect_chain=p_row["redirect_chain"],
                    redirect_hops=p_row["redirect_hops"],
                    response_time_ms=p_row["response_time_ms"],
                    html_bytes=p_row["html_bytes"],
                    render_mode=p_row["render_mode"],
                    title=p_row["title"],
                    title_length=p_row["title_length"],
                    meta_description=p_row["meta_description"],
                    meta_description_length=p_row["meta_description_length"],
                    canonical_url=p_row["canonical_url"],
                    canonical_valid=p_row["canonical_valid"],
                    canonical_issue=p_row["canonical_issue"],
                    robots_meta=p_row["robots_meta"],
                    x_robots_tag=p_row["x_robots_tag"],
                    is_indexable=p_row["is_indexable"],
                    h1_count=p_row["h1_count"],
                    h1_texts=p_row["h1_texts"],
                    heading_hierarchy_valid=p_row["heading_hierarchy_valid"],
                    heading_outline=p_row["heading_outline"],
                    word_count=p_row["word_count"],
                    content_hash=p_row["content_hash"],
                    is_thin_content=p_row["is_thin_content"],
                    is_duplicate_content=p_row["path"] in duplicate_paths,
                    images_total=p_row["images_total"],
                    images_missing_alt=p_row["images_missing_alt"],
                    large_images_count=p_row["large_images_count"],
                    internal_links_count=p_row["internal_links_count"],
                    broken_links_count=p_row["broken_links_count"],
                    broken_links=p_row["broken_links"],
                    affiliate_links_count=p_row["affiliate_links_count"],
                    affiliate_links_missing_sponsored=p_row["affiliate_links_missing_sponsored"],
                    has_affiliate_disclosure=p_row["has_affiliate_disclosure"],
                    has_breadcrumbs=p_row["has_breadcrumbs"],
                    structured_data_valid=p_row["structured_data_valid"],
                    structured_data_types=p_row["structured_data_types"],
                    structured_data_errors=p_row["structured_data_errors"],
                    mobile_viewport_ok=p_row["mobile_viewport_ok"],
                    seo_score=score,
                    raw_checks={
                        "fetch_backend": fetch_backend,
                        "limitations": p_row["audit_limitations"],
                    },
                )
            )
        SeoPageAuditResult.objects.bulk_create(page_objects)

        new_alerts, resolved_alerts = _sync_alerts_lifecycle(
            scan_run=scan_run,
            detected_issues=issues,
            audited_urls=audited_urls,
            global_checks_ran=global_checks_ran,
        )

        crit = sum(1 for i in issues if i["severity"] == "critical")
        high = sum(1 for i in issues if i["severity"] == "high")
        med = sum(1 for i in issues if i["severity"] == "medium")
        low = sum(1 for i in issues if i["severity"] == "low")
        avg_score = round(sum(p.seo_score for p in page_objects) / len(page_objects)) if page_objects else 0

        scan_run.status = SeoScanRun.Status.COMPLETED
        scan_run.finished_at = timezone.now()
        scan_run.pages_scanned = len(page_objects)
        scan_run.pages_indexable = indexable_pages_count
        scan_run.issues_found = len(issues)
        scan_run.critical_count = crit
        scan_run.high_count = high
        scan_run.medium_count = med
        scan_run.low_count = low
        scan_run.score = avg_score
        scan_run.render_mode = render_mode_summary
        scan_run.summary = {
            "fetch_backend": fetch_backend,
            "new_alerts": new_alerts,
            "resolved_alerts": resolved_alerts,
            "sitemap_ok": sitemap_health["sitemap_ok"],
            "robots_ok": sitemap_health["robots_ok"],
            "limitations": (
                ["اكتمل الفحص على HTML الأولي الناتج من الخادم؛ فحص CSR عبر Playwright غير مفعّل."]
                if not cfg.enable_playwright_csr_audit
                else []
            ),
        }
        scan_run.save()

        # Persist real historical snapshot when full site is scanned
        if global_checks_ran:
            from seo.selectors import get_seo_overview_data
            overview = get_seo_overview_data()
            SeoOverviewSnapshot.objects.create(
                scan_run=scan_run,
                total_indexable_pages=overview["counts"]["indexable_pages"],
                total_products=overview["counts"]["products"],
                total_categories=overview["counts"]["categories"],
                total_articles=overview["counts"]["articles"],
                missing_title_count=overview["issues"]["missing_seo_title"],
                missing_description_count=overview["issues"]["missing_meta_description"],
                canonical_issues_count=overview["issues"]["canonical_issues"],
                duplicate_content_count=overview["issues"]["duplicate_content"],
                structured_data_errors_count=overview["issues"]["structured_data_errors"],
                broken_links_count=overview["issues"]["broken_links"],
                missing_h1_count=overview["issues"]["missing_h1"],
                images_missing_alt_count=overview["issues"]["images_missing_alt"],
                thin_content_count=overview["issues"]["thin_content"],
                sitemap_ok=sitemap_health["sitemap_ok"],
                robots_ok=sitemap_health["robots_ok"],
                gsc_connected=overview["integrations"]["gsc"]["configured"],
                avg_seo_score=float(avg_score),
            )

        dispatch_seo_notification(
            title=f"اكتمل فحص SEO (#{scan_run.pk})",
            message=f"تم فحص {scan_run.pages_scanned} صفحة بدرجة صحة {scan_run.score}/100 ({scan_run.critical_count} حرج، {scan_run.high_count} عالي).",
            notification_type="scan_completed",
            severity="critical" if scan_run.critical_count > 0 else "info",
            status_snapshot=scan_run.status,
            scan_run=scan_run,
        )

        # Generate grounded recommendations from latest findings
        from seo.recommendations import generate_seo_recommendations
        generate_seo_recommendations(scan_run=scan_run)

    except Exception as exc:
        logger.exception("SEO audit scan #%s failed", scan_run.pk)
        scan_run.status = SeoScanRun.Status.FAILED
        scan_run.finished_at = timezone.now()
        scan_run.error_message = str(exc)[:1000]
        scan_run.save(update_fields=["status", "finished_at", "error_message"])
    return scan_run
