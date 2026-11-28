from __future__ import annotations

import html
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from django.conf import settings

from catalog.models import Brand, Category, Product
from seo.metadata_builder import build_canonical_url, resolve_page_seo_context
from seo.models import BlogArticle


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def _render_breadcrumbs_html(breadcrumbs: list[tuple[str, str]]) -> str:
    if not breadcrumbs:
        return ""
    parts: list[str] = []
    for idx, (label, href) in enumerate(breadcrumbs):
        if idx < len(breadcrumbs) - 1:
            parts.append(f'<a href="{_esc(href)}">{_esc(label)}</a>')
        else:
            parts.append(f'<span aria-current="page">{_esc(label)}</span>')
    sep = ' <span aria-hidden="true">/</span> '
    return f'<nav aria-label="مسار التصفح breadcrumb" class="breadcrumbs">{sep.join(parts)}</nav>'


def _render_body_for_context(ctx: dict[str, Any]) -> str:
    page_type = ctx["page_type"]
    store = ctx["store"]
    seo_cfg = ctx["seo_cfg"]
    store_name = store.store_name or "رَوْنَق"
    breadcrumbs = ctx["extra"].get("breadcrumbs") or []

    if not ctx["found"]:
        return (
            '<main class="ssr-shell" dir="rtl" lang="ar">'
            '<h1>الصفحة غير موجودة (404)</h1>'
            '<p>لم يتم العثور على الصفحة المطلوبة.</p>'
            '<p><a href="/">العودة إلى الرئيسية</a> | <a href="/category/all">جميع المنتجات</a></p>'
            "</main>"
        )

    if page_type == "home":
        categories = list(Category.objects.filter(is_active=True, parent__isnull=True).order_by("sort_order")[:12])
        products = list(Product.objects.filter(is_active=True).select_related("category", "brand").order_by("-is_featured", "-created_at")[:12])
        articles = list(BlogArticle.objects.filter(is_published=True).order_by("-published_at")[:6])
        cat_links = "".join(f'<li><a href="/category/{_esc(c.slug)}">{_esc(c.name)}</a></li>' for c in categories)
        prod_links = "".join(f'<li><a href="/product/{_esc(p.slug)}">{_esc(p.name)}</a></li>' for p in products)
        art_links = "".join(f'<li><a href="/blog/{_esc(a.slug)}">{_esc(a.title)}</a></li>' for a in articles)
        return (
            f'<main class="ssr-shell" dir="rtl" lang="ar">'
            f'<h1>{_esc(store_name)} — {_esc(store.tagline or "رونقكِ بأفضل سعر")}</h1>'
            f'<p>{_esc(ctx["description"])}</p>'
            f'<section><h2>الأقسام الرئيسية</h2><ul>{cat_links}</ul></section>'
            f'<section><h2>أبرز المنتجات المتاحة للمقارنة</h2><ul>{prod_links}</ul></section>'
            + (f'<section><h2>أحدث الأدلة والمقالات</h2><ul>{art_links}</ul></section>' if art_links else "")
            + f'<aside class="affiliate-disclosure"><p>{_esc(seo_cfg.affiliate_disclosure_text)}</p></aside>'
            + f'<nav aria-label="روابط مساعدة"><a href="/category/all">كل المنتجات</a> | <a href="/blog">المقالات</a> | <a href="/affiliate-disclosure">الإفصاح عن العمولة</a> | <a href="/about">عن المنصة</a></nav>'
            + "</main>"
        )

    if page_type == "product":
        product: Product = ctx["entity"]
        offers = ctx["extra"].get("offers") or []
        editorial = product.affiliate_content or {}
        img_tags: list[str] = []
        gallery = list(product.images.all())
        if gallery:
            for img in gallery:
                if img.image:
                    alt_attr = f' alt="{_esc(img.alt_text)}"' if img.alt_text else ""
                    img_tags.append(f'<img src="{_esc(img.image.url)}"{alt_attr} />')
        else:
            primary_img = (product.attributes or {}).get("_primary_image")
            if primary_img:
                alt_attr = f' alt="{_esc(product.primary_image_alt)}"' if product.primary_image_alt else ""
                img_tags.append(f'<img src="{_esc(primary_img)}"{alt_attr} />')

        offers_html = ""
        if offers:
            offer_items = []
            for offer in offers:
                if offer.in_stock is False:
                    continue
                offer_items.append(
                    f'<li><span>{_esc(offer.store.name)}</span> — '
                    f'<strong>{_esc(offer.price_sar)} ر.س</strong> '
                    f'<a href="/go/{offer.pk}" rel="nofollow sponsored noopener">انتقل إلى {_esc(offer.store.name)}</a></li>'
                )
            if offer_items:
                offers_html = f'<section><h2>مقارنة عروض المتاجر الشريكة</h2><ul>{"".join(offer_items)}</ul></section>'

        editorial_parts: list[str] = []
        if editorial.get("overview"):
            editorial_parts.append(f'<section><h2>نظرة عامة على المنتج</h2><p>{_esc(editorial["overview"])}</p></section>')
        if editorial.get("detailed_features"):
            items = "".join(f"<li>{_esc(x)}</li>" for x in editorial["detailed_features"] if x)
            if items:
                editorial_parts.append(f'<section><h2>أبرز المميزات</h2><ul>{items}</ul></section>')
        if editorial.get("pros") or editorial.get("cons"):
            pros = "".join(f"<li>{_esc(x)}</li>" for x in (editorial.get("pros") or []) if x)
            cons = "".join(f"<li>{_esc(x)}</li>" for x in (editorial.get("cons") or []) if x)
            editorial_parts.append(
                "<section><h2>المميزات والعيوب</h2>"
                + (f"<h3>المميزات</h3><ul>{pros}</ul>" if pros else "")
                + (f"<h3>العيوب</h3><ul>{cons}</ul>" if cons else "")
                + "</section>"
            )
        if editorial.get("who_should_buy"):
            editorial_parts.append(f'<section><h2>لمن يناسب هذا المنتج؟</h2><p>{_esc(editorial["who_should_buy"])}</p></section>')
        if editorial.get("who_should_avoid"):
            editorial_parts.append(f'<section><h2>متى يُنصح بتجنبه؟</h2><p>{_esc(editorial["who_should_avoid"])}</p></section>')
        if editorial.get("buying_advice"):
            editorial_parts.append(f'<section><h2>نصائح الشراء</h2><p>{_esc(editorial["buying_advice"])}</p></section>')
        if editorial.get("faqs"):
            faq_items = "".join(
                f'<div><h3>{_esc(f.get("question"))}</h3><p>{_esc(f.get("answer"))}</p></div>'
                for f in editorial["faqs"]
                if isinstance(f, dict) and f.get("question") and f.get("answer")
            )
            if faq_items:
                editorial_parts.append(f'<section><h2>الأسئلة الشائعة</h2>{faq_items}</section>')

        related = list(
            Product.objects.filter(category_id=product.category_id, is_active=True)
            .exclude(pk=product.pk)
            .only("slug", "name")[:4]
        )
        related_html = ""
        if related:
            rel_links = "".join(f'<li><a href="/product/{_esc(r.slug)}">{_esc(r.name)}</a></li>' for r in related)
            related_html = f'<section><h2>منتجات بديلة ومشابهة</h2><ul>{rel_links}</ul></section>'

        cat_link = (
            f'<a href="/category/{_esc(product.category.slug)}">{_esc(product.category.name)}</a>'
            if product.category_id and product.category
            else '<a href="/category/all">المنتجات</a>'
        )
        brand_link = (
            f' | <a href="/brand/{_esc(product.brand.slug)}">{_esc(product.brand.name)}</a>'
            if product.brand_id and product.brand
            else ""
        )

        return (
            f'<main class="ssr-shell" dir="rtl" lang="ar">'
            f'{_render_breadcrumbs_html(breadcrumbs)}'
            f'<h1>{_esc(product.name)}</h1>'
            f'<div class="product-media">{"".join(img_tags)}</div>'
            f'<section><h2>وصف المنتج</h2><p>{_esc(product.description or "")}</p></section>'
            f'{offers_html}'
            f'{"".join(editorial_parts)}'
            f'{related_html}'
            f'<aside class="affiliate-disclosure"><p>{_esc(seo_cfg.affiliate_disclosure_text)}</p>'
            f'<p><a href="/affiliate-disclosure">تفاصيل الإفصاح عن روابط العمولة</a> | {cat_link}{brand_link}</p></aside>'
            "</main>"
        )

    if page_type == "category":
        cat: Category | None = ctx["entity"]
        qs = Product.objects.filter(is_active=True).only("slug", "name")
        if cat:
            qs = qs.filter(category=cat)
        products = list(qs[:24])
        prod_list = "".join(f'<li><a href="/product/{_esc(p.slug)}">{_esc(p.name)}</a></li>' for p in products)
        heading = cat.name if cat else "جميع المنتجات"
        desc_text = cat.description if (cat and cat.description) else ctx["description"]
        return (
            f'<main class="ssr-shell" dir="rtl" lang="ar">'
            f'{_render_breadcrumbs_html(breadcrumbs)}'
            f'<h1>{_esc(heading)}</h1>'
            f'<section><h2>دليل القسم</h2><p>{_esc(desc_text)}</p></section>'
            f'<section><h2>المنتجات المتاحة</h2><ul>{prod_list}</ul></section>'
            f'<aside class="affiliate-disclosure"><p>{_esc(seo_cfg.affiliate_disclosure_text)}</p></aside>'
            "</main>"
        )

    if page_type == "brand":
        brand: Brand = ctx["entity"]
        products = list(Product.objects.filter(brand=brand, is_active=True).only("slug", "name")[:24])
        prod_list = "".join(f'<li><a href="/product/{_esc(p.slug)}">{_esc(p.name)}</a></li>' for p in products)
        return (
            f'<main class="ssr-shell" dir="rtl" lang="ar">'
            f'{_render_breadcrumbs_html(breadcrumbs)}'
            f'<h1>{_esc(brand.name)}</h1>'
            f'<section><h2>نبذة عن العلامة التجارية</h2><p>{_esc(brand.description or ctx["description"])}</p></section>'
            f'<section><h2>منتجات {_esc(brand.name)}</h2><ul>{prod_list}</ul></section>'
            f'<aside class="affiliate-disclosure"><p>{_esc(seo_cfg.affiliate_disclosure_text)}</p></aside>'
            "</main>"
        )

    if page_type == "article":
        if ctx["path"] == "/blog":
            articles = list(BlogArticle.objects.filter(is_published=True).order_by("-published_at")[:30])
            items = "".join(
                f'<li><a href="/blog/{_esc(a.slug)}">{_esc(a.title)}</a><p>{_esc(a.excerpt)}</p></li>'
                for a in articles
            )
            return (
                f'<main class="ssr-shell" dir="rtl" lang="ar">'
                f'{_render_breadcrumbs_html(breadcrumbs)}'
                f'<h1>مجلة وأدلة الشراء — {_esc(store_name)}</h1>'
                f'<p>{_esc(ctx["description"])}</p>'
                f'<ul>{items}</ul>'
                "</main>"
            )
        article: BlogArticle = ctx["entity"]
        img_tag = ""
        if article.featured_image:
            alt_attr = f' alt="{_esc(article.featured_image_alt)}"' if article.featured_image_alt else ""
            img_tag = f'<img src="{_esc(article.featured_image)}"{alt_attr} />'
        related_html = ""
        rel_products = list(article.related_products.filter(is_active=True).only("slug", "name")[:8])
        if rel_products:
            links = "".join(f'<li><a href="/product/{_esc(p.slug)}">{_esc(p.name)}</a></li>' for p in rel_products)
            related_html = f'<section><h2>المنتجات المذكورة في المقال</h2><ul>{links}</ul></section>'
        disclosure_html = (
            f'<aside class="affiliate-disclosure"><p>{_esc(seo_cfg.affiliate_disclosure_text)}</p></aside>'
            if article.has_affiliate_disclosure
            else ""
        )
        cat_link = (
            f'<p><a href="/category/{_esc(article.category.slug)}">تصفح قسم {_esc(article.category.name)}</a></p>'
            if article.category_id and article.category
            else ""
        )
        return (
            f'<main class="ssr-shell" dir="rtl" lang="ar">'
            f'{_render_breadcrumbs_html(breadcrumbs)}'
            f'<article><h1>{_esc(article.title)}</h1>'
            f'{img_tag}'
            f'<div class="article-body"><p>{_esc(article.content)}</p></div>'
            f'{related_html}{cat_link}{disclosure_html}'
            f'</article></main>'
        )

    # Static / Landing / Built-in info
    entity = ctx["entity"]
    if entity is not None:
        return (
            f'<main class="ssr-shell" dir="rtl" lang="ar">'
            f'{_render_breadcrumbs_html(breadcrumbs)}'
            f'<h1>{_esc(entity.title)}</h1>'
            f'<div class="page-content"><p>{_esc(entity.content)}</p></div>'
            f'<p><a href="/">الرئيسية</a> | <a href="/category/all">المنتجات</a></p>'
            "</main>"
        )
    heading = ctx["extra"].get("heading") or ctx["title"]
    summary = ctx["extra"].get("summary") or ctx["description"]
    return (
        f'<main class="ssr-shell" dir="rtl" lang="ar">'
        f'{_render_breadcrumbs_html(breadcrumbs)}'
        f'<h1>{_esc(heading)}</h1>'
        f'<p>{_esc(summary)}</p>'
        f'<p><a href="/">الرئيسية</a> | <a href="/category/all">المنتجات</a> | <a href="/affiliate-disclosure">الإفصاح عن العمولة</a></p>'
        "</main>"
    )


@lru_cache(maxsize=2)
def _load_spa_shell_template() -> str | None:
    custom = getattr(settings, "SEO_SPA_INDEX_HTML_PATH", "")
    candidates = [
        Path(custom) if custom else None,
        Path(settings.BASE_DIR).parent / "frontend" / "dist" / "index.html",
    ]
    for path in candidates:
        if path and path.is_file():
            try:
                return path.read_text(encoding="utf-8")
            except OSError:
                continue
    return None


def _build_head_tags(ctx: dict[str, Any]) -> str:
    tags = [
        f'<title>{_esc(ctx["title"])}</title>',
        f'<meta name="description" content="{_esc(ctx["description"])}" />' if ctx["description"] else "",
        f'<meta name="robots" content="{_esc(ctx["robots"])}" />',
        f'<link rel="canonical" href="{_esc(ctx["canonical"])}" />',
        f'<meta property="og:locale" content="ar_SA" />',
        f'<meta property="og:type" content="{_esc(ctx["og_type"])}" />',
        f'<meta property="og:title" content="{_esc(ctx["title"])}" />',
        f'<meta property="og:description" content="{_esc(ctx["description"])}" />' if ctx["description"] else "",
        f'<meta property="og:url" content="{_esc(ctx["canonical"])}" />',
        f'<meta property="og:image" content="{_esc(ctx["og_image"])}" />' if ctx["og_image"] else "",
    ]
    for schema in ctx.get("schemas") or []:
        serialized = json.dumps(schema, ensure_ascii=False).replace("</", "<\\/")
        tags.append(f'<script type="application/ld+json">{serialized}</script>')
    return "\n    ".join(t for t in tags if t)


def render_public_ssr_html(path: str, *, base_url_override: str | None = None, include_spa_bundle: bool = True) -> tuple[int, str, dict[str, Any]]:
    """Render full initial HTML5 + SEO head metadata + JSON-LD + semantic body for a public route."""
    ctx = resolve_page_seo_context(path, base_url_override=base_url_override)
    head_tags = _build_head_tags(ctx)
    body_html = _render_body_for_context(ctx)

    shell = _load_spa_shell_template() if include_spa_bundle else None
    if shell:
        cleaned = re.sub(r"<title>.*?</title>", "", shell, flags=re.IGNORECASE | re.DOTALL)
        cleaned = re.sub(r'<meta[^>]+name=["\']description["\'][^>]*>', "", cleaned, flags=re.IGNORECASE)
        cleaned = cleaned.replace("</head>", f"    {head_tags}\n  </head>", 1)
        cleaned = cleaned.replace('<div id="app"></div>', f'<div id="app">{body_html}</div>', 1)
        return ctx["status_code"], cleaned, ctx

    html_doc = (
        '<!DOCTYPE html>\n'
        '<html lang="ar" dir="rtl">\n'
        "  <head>\n"
        '    <meta charset="UTF-8" />\n'
        '    <meta name="viewport" content="width=device-width, initial-scale=1.0" />\n'
        f"    {head_tags}\n"
        "  </head>\n"
        "  <body>\n"
        f'    <div id="app">{body_html}</div>\n'
        "  </body>\n"
        "</html>\n"
    )
    return ctx["status_code"], html_doc, ctx
