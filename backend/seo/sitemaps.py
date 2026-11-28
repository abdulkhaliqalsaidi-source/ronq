from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any

from django.utils import timezone

from catalog.models import Brand, Category, Product
from core.models import StaticPage
from seo.metadata_builder import build_canonical_url, normalize_base_url
from seo.models import BlogArticle, SeoSettings


def _is_noindex(directive: str | None) -> bool:
    return "noindex" in (directive or "").lower()


def build_robots_txt(*, base_url_override: str | None = None) -> str:
    """Build dynamic robots.txt respecting SeoSettings.site_indexing_enabled and custom rules."""
    cfg = SeoSettings.get_solo()
    base_url = normalize_base_url(base_url_override or cfg.public_base_url)
    if not cfg.site_indexing_enabled:
        return (
            "User-agent: *\n"
            "Disallow: /\n"
            f"# Indexing disabled in SeoSettings\n"
        )
    content = (cfg.robots_txt_content or "").strip()
    if not content:
        content = (
            "User-agent: *\n"
            "Allow: /\n"
            "Disallow: /dashboard/\n"
            "Disallow: /api/\n"
            "Disallow: /go/\n"
            "Disallow: /compare\n"
            "Disallow: /wishlist\n"
        )
    sitemap_line = f"Sitemap: {base_url}/sitemap.xml"
    if cfg.sitemap_enabled and "sitemap:" not in content.lower():
        content = f"{content}\n\n{sitemap_line}\n"
    elif not content.endswith("\n"):
        content += "\n"
    return content


def _get_section_entries(section: str, base_url: str, cfg: SeoSettings) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    if section == "pages" and cfg.sitemap_include_pages:
        if not _is_noindex(cfg.homepage_robots):
            entries.append({"loc": build_canonical_url(base_url, "/"), "changefreq": "daily", "priority": "1.0"})
        for path in ("/about", "/customer-care", "/affiliate-disclosure", "/blog"):
            entries.append({"loc": build_canonical_url(base_url, path), "changefreq": "weekly", "priority": "0.6"})
        for page in StaticPage.objects.filter(is_published=True).only("slug", "page_type", "robots_directive", "updated_at"):
            if _is_noindex(page.robots_directive):
                continue
            prefix = "/landing/" if page.page_type == StaticPage.PageType.LANDING else "/pages/"
            entries.append({
                "loc": build_canonical_url(base_url, f"{prefix}{page.slug}"),
                "lastmod": page.updated_at.date().isoformat(),
                "changefreq": "weekly",
                "priority": "0.7" if page.page_type == StaticPage.PageType.LANDING else "0.5",
            })
    elif section == "categories" and cfg.sitemap_include_categories:
        entries.append({"loc": build_canonical_url(base_url, "/category/all"), "changefreq": "daily", "priority": "0.8"})
        for cat in Category.objects.filter(is_active=True).only("slug", "robots_directive"):
            if _is_noindex(cat.robots_directive):
                continue
            entries.append({
                "loc": build_canonical_url(base_url, f"/category/{cat.slug}"),
                "changefreq": "daily",
                "priority": "0.8",
            })
    elif section == "brands" and cfg.sitemap_include_brands:
        for brand in Brand.objects.filter(is_active=True).only("slug", "robots_directive"):
            if _is_noindex(brand.robots_directive):
                continue
            entries.append({
                "loc": build_canonical_url(base_url, f"/brand/{brand.slug}"),
                "changefreq": "weekly",
                "priority": "0.7",
            })
    elif section == "products" and cfg.sitemap_include_products:
        for prod in Product.objects.filter(is_active=True).only("slug", "robots_directive", "updated_at"):
            if _is_noindex(prod.robots_directive):
                continue
            entries.append({
                "loc": build_canonical_url(base_url, f"/product/{prod.slug}"),
                "lastmod": prod.updated_at.date().isoformat(),
                "changefreq": "daily",
                "priority": "0.9",
            })
    elif section == "articles" and cfg.sitemap_include_articles:
        for art in BlogArticle.objects.filter(is_published=True).only("slug", "robots_directive", "updated_at"):
            if _is_noindex(art.robots_directive):
                continue
            entries.append({
                "loc": build_canonical_url(base_url, f"/blog/{art.slug}"),
                "lastmod": art.updated_at.date().isoformat(),
                "changefreq": "weekly",
                "priority": "0.7",
            })
    return entries


def build_sitemap_index_xml(*, base_url_override: str | None = None) -> str:
    cfg = SeoSettings.get_solo()
    base_url = normalize_base_url(base_url_override or cfg.public_base_url)
    root = ET.Element("sitemapindex", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    today = timezone.localdate().isoformat()
    sections = []
    if cfg.sitemap_include_pages:
        sections.append("pages")
    if cfg.sitemap_include_categories:
        sections.append("categories")
    if cfg.sitemap_include_brands:
        sections.append("brands")
    if cfg.sitemap_include_products:
        sections.append("products")
    if cfg.sitemap_include_articles:
        sections.append("articles")

    for section in sections:
        el = ET.SubElement(root, "sitemap")
        ET.SubElement(el, "loc").text = f"{base_url}/sitemaps/{section}.xml"
        ET.SubElement(el, "lastmod").text = today
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")


def build_section_sitemap_xml(section: str, *, base_url_override: str | None = None) -> str:
    cfg = SeoSettings.get_solo()
    base_url = normalize_base_url(base_url_override or cfg.public_base_url)
    entries = _get_section_entries(section, base_url, cfg)
    root = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for item in entries:
        url_el = ET.SubElement(root, "url")
        ET.SubElement(url_el, "loc").text = item["loc"]
        if item.get("lastmod"):
            ET.SubElement(url_el, "lastmod").text = item["lastmod"]
        if item.get("changefreq"):
            ET.SubElement(url_el, "changefreq").text = item["changefreq"]
        if item.get("priority"):
            ET.SubElement(url_el, "priority").text = item["priority"]
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")


def get_sitemap_health_summary(*, base_url_override: str | None = None) -> dict[str, Any]:
    cfg = SeoSettings.get_solo()
    base_url = normalize_base_url(base_url_override or cfg.public_base_url)
    sections_summary: dict[str, int] = {}
    total_urls = 0
    for sec in ("pages", "categories", "brands", "products", "articles"):
        cnt = len(_get_section_entries(sec, base_url, cfg))
        sections_summary[sec] = cnt
        total_urls += cnt

    xml_valid = True
    xml_error = ""
    try:
        ET.fromstring(build_sitemap_index_xml(base_url_override=base_url))
        for sec in ("pages", "categories", "brands", "products", "articles"):
            ET.fromstring(build_section_sitemap_xml(sec, base_url_override=base_url))
    except ET.ParseError as exc:
        xml_valid = False
        xml_error = str(exc)

    robots_txt = build_robots_txt(base_url_override=base_url)
    robots_blocks_important = not cfg.site_indexing_enabled or any(
        line.strip().lower() in {"disallow: /", "disallow: /product/", "disallow: /category/", "disallow: /blog/"}
        for line in robots_txt.splitlines()
    )

    return {
        "sitemap_enabled": cfg.sitemap_enabled,
        "sitemap_index_url": f"{base_url}/sitemap.xml",
        "xml_valid": xml_valid,
        "xml_error": xml_error,
        "total_urls": total_urls,
        "sections": sections_summary,
        "sitemap_ok": bool(cfg.sitemap_enabled and xml_valid and total_urls > 0),
        "robots_txt": robots_txt,
        "robots_url": f"{base_url}/robots.txt",
        "site_indexing_enabled": cfg.site_indexing_enabled,
        "robots_blocks_important": robots_blocks_important,
        "robots_ok": bool(cfg.site_indexing_enabled and not robots_blocks_important),
    }
