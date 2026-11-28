from __future__ import annotations

import logging
import re
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from django.utils import timezone

from affiliate.selectors import get_public_product_offers
from catalog.models import Brand, Category, Product
from core.models import StaticPage, StoreSettings
from seo.models import BlogArticle, SeoSettings

logger = logging.getLogger(__name__)


def normalize_base_url(raw_url: str | None) -> str:
    url = (raw_url or "https://rawnaq.sa").strip().rstrip("/")
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        return "https://rawnaq.sa"
    return urlunsplit((parts.scheme, parts.netloc, "", "", "")).rstrip("/")


def build_canonical_url(base_url: str, path: str, override: str = "") -> str:
    cleaned_override = (override or "").strip()
    if cleaned_override:
        return cleaned_override
    clean_path = "/" + path.lstrip("/") if path else "/"
    if clean_path != "/" and clean_path.endswith("/"):
        clean_path = clean_path.rstrip("/")
    return f"{normalize_base_url(base_url)}{clean_path}"


def _clean_text(text: str | None, max_len: int = 160) -> str:
    collapsed = re.sub(r"\s+", " ", (text or "").strip())
    return collapsed[:max_len].strip()


def _format_title(page_title: str, store_name: str, template: str) -> str:
    cleaned = _clean_text(page_title, 180)
    if not cleaned:
        return store_name
    if store_name and store_name in cleaned:
        return cleaned
    tpl = template or "{title} | {store_name}"
    try:
        return tpl.format(title=cleaned, store_name=store_name)[:200]
    except Exception:
        return f"{cleaned} | {store_name}"[:200]


def _breadcrumb_schema(base_url: str, items: list[tuple[str, str]]) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx,
                "name": name,
                "item": build_canonical_url(base_url, url),
            }
            for idx, (name, url) in enumerate(items, start=1)
        ],
    }


def _organization_schema(base_url: str, store: StoreSettings) -> dict[str, Any]:
    logo_url = ""
    if store.logo:
        logo_val = str(store.logo)
        logo_url = logo_val if logo_val.startswith("http") else build_canonical_url(base_url, f"/media/{logo_val.lstrip('/')}")
    schema: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": store.store_name or "رَوْنَق",
        "url": normalize_base_url(base_url),
        "description": _clean_text(store.footer_description or store.tagline, 300),
    }
    if logo_url:
        schema["logo"] = logo_url
    return schema


def _website_schema(base_url: str, store: StoreSettings) -> dict[str, Any]:
    root = normalize_base_url(base_url)
    return {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": store.store_name or "رَوْنَق",
        "url": root,
        "potentialAction": {
            "@type": "SearchAction",
            "target": f"{root}/category/all?search={{search_term_string}}",
            "query-input": "required name=search_term_string",
        },
    }


def _product_schemas(product: Product, base_url: str, store: StoreSettings) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    canonical = build_canonical_url(base_url, f"/product/{product.slug}", product.canonical_url)
    images: list[str] = []
    for img in product.images.all():
        if img.image:
            val = img.image.url
            images.append(val if val.startswith("http") else build_canonical_url(base_url, val))
    primary_attr = (product.attributes or {}).get("_primary_image")
    if not images and isinstance(primary_attr, str) and primary_attr.strip():
        images.append(
            primary_attr.strip()
            if primary_attr.strip().startswith("http")
            else build_canonical_url(base_url, primary_attr.strip())
        )

    schema: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": product.name,
        "url": canonical,
        "description": _clean_text(product.seo_description or product.description or product.name, 300),
    }
    if images:
        schema["image"] = images
    if product.sku:
        schema["sku"] = product.sku
    if product.brand_id and product.brand:
        schema["brand"] = {"@type": "Brand", "name": product.brand.name}

    gtin = re.sub(r"\s+", "", product.barcode or "")
    gtin_key = {8: "gtin8", 12: "gtin12", 13: "gtin13", 14: "gtin14"}.get(len(gtin))
    if gtin_key and gtin.isdigit():
        schema[gtin_key] = gtin

    # Affiliate-honest offers: ONLY fresh, in-stock, active partner offers with valid HTTPS URLs.
    # Do NOT portray the affiliate site as a direct merchant with direct cart/checkout.
    now = timezone.now()
    all_offers = list(get_public_product_offers(product=product))
    fresh_offers = [
        o for o in all_offers
        if not o.is_stale(now=now) and o.in_stock is True and o.price_sar and o.price_sar > 0
    ]
    if fresh_offers:
        prices = [o.price_sar for o in fresh_offers]
        schema["offers"] = {
            "@type": "AggregateOffer",
            "priceCurrency": "SAR",
            "lowPrice": f"{min(prices):.2f}",
            "highPrice": f"{max(prices):.2f}",
            "offerCount": len(fresh_offers),
            "url": canonical,
        }

    # Never fabricate ratings: include AggregateRating only when verified DB count & score exist.
    if product.rating_cache and float(product.rating_cache) > 0 and product.reviews_count_cache > 0:
        schema["aggregateRating"] = {
            "@type": "AggregateRating",
            "ratingValue": float(product.rating_cache),
            "reviewCount": int(product.reviews_count_cache),
        }

    breadcrumbs: list[tuple[str, str]] = [("الرئيسية", "/")]
    if product.category_id and product.category:
        breadcrumbs.append((product.category.name, f"/category/{product.category.slug}"))
    breadcrumbs.append((product.name, f"/product/{product.slug}"))
    schemas: list[dict[str, Any]] = [schema, _breadcrumb_schema(base_url, breadcrumbs)]

    faqs = (product.affiliate_content or {}).get("faqs") or []
    valid_faqs = [f for f in faqs if isinstance(f, dict) and f.get("question") and f.get("answer")]
    if valid_faqs:
        schemas.append({
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": str(f["question"]).strip(),
                    "acceptedAnswer": {"@type": "Answer", "text": str(f["answer"]).strip()},
                }
                for f in valid_faqs
            ],
        })

    return schemas, {"offers": all_offers, "fresh_offers_count": len(fresh_offers), "images": images, "breadcrumbs": breadcrumbs}


def resolve_page_seo_context(path: str, *, base_url_override: str | None = None) -> dict[str, Any]:
    """Resolve dynamic SEO metadata, canonical, robots, OG, JSON-LD, and entity context for any public route."""
    seo_cfg = SeoSettings.get_solo()
    store = StoreSettings.get_solo()
    base_url = normalize_base_url(base_url_override or seo_cfg.public_base_url)
    store_name = store.store_name or "رَوْنَق"
    clean_path = "/" + (path or "").strip().lstrip("/")
    if clean_path != "/" and clean_path.endswith("/"):
        clean_path = clean_path.rstrip("/")

    site_robots_prefix = "" if seo_cfg.site_indexing_enabled else "noindex, nofollow"
    default_og_image = ""
    if store.logo:
        logo_val = str(store.logo)
        default_og_image = logo_val if logo_val.startswith("http") else build_canonical_url(base_url, f"/media/{logo_val.lstrip('/')}")

    # 1. Homepage
    if clean_path == "/":
        raw_title = seo_cfg.homepage_seo_title or f"{store_name} — {store.tagline or 'رونقكِ بأفضل سعر'}"
        desc = _clean_text(
            seo_cfg.homepage_seo_description
            or f"{store_name} — دليلك لمقارنة أفضل عروض الجمال والعناية بالبشرة والعطور والمكملات والأزياء عبر المتاجر الشريكة في السعودية والخليج.",
            165,
        )
        robots = site_robots_prefix or (seo_cfg.homepage_robots or "index, follow")
        canonical = build_canonical_url(base_url, "/", seo_cfg.homepage_canonical_url)
        return {
            "found": True,
            "status_code": 200,
            "page_type": "home",
            "object_id": "home",
            "path": "/",
            "title": raw_title,
            "description": desc,
            "robots": robots,
            "canonical": canonical,
            "og_type": "website",
            "og_image": default_og_image,
            "schemas": [_organization_schema(base_url, store), _website_schema(base_url, store)],
            "seo_cfg": seo_cfg,
            "store": store,
            "base_url": base_url,
            "entity": None,
            "extra": {},
        }

    # 2. Product page: /product/<slug>
    if clean_path.startswith("/product/"):
        slug = clean_path[len("/product/"):].split("/")[0]
        product = (
            Product.objects.filter(slug=slug, is_active=True)
            .select_related("category", "brand")
            .prefetch_related("images")
            .first()
        )
        if not product:
            return {
                "found": False,
                "status_code": 404,
                "page_type": "other",
                "object_id": "",
                "path": clean_path,
                "title": f"المنتج غير موجود | {store_name}",
                "description": "المنتج المطلوب غير متاح حالياً.",
                "robots": "noindex, nofollow",
                "canonical": build_canonical_url(base_url, clean_path),
                "og_type": "website",
                "og_image": default_og_image,
                "schemas": [],
                "seo_cfg": seo_cfg,
                "store": store,
                "base_url": base_url,
                "entity": None,
                "extra": {},
            }
        raw_title = product.seo_title or _format_title(product.name, store_name, seo_cfg.default_title_template)
        raw_desc = product.seo_description or product.description or f"قارن أسعار {product.name} عبر المتاجر الشريكة المعتمدة في السعودية والخليج."
        robots = site_robots_prefix or (product.robots_directive or "index, follow")
        canonical = build_canonical_url(base_url, f"/product/{product.slug}", product.canonical_url)
        schemas, extra = _product_schemas(product, base_url, store)
        return {
            "found": True,
            "status_code": 200,
            "page_type": "product",
            "object_id": str(product.pk),
            "path": f"/product/{product.slug}",
            "title": _clean_text(raw_title, 200),
            "description": _clean_text(raw_desc, 165),
            "robots": robots,
            "canonical": canonical,
            "og_type": "product",
            "og_image": extra["images"][0] if extra["images"] else default_og_image,
            "schemas": schemas,
            "seo_cfg": seo_cfg,
            "store": store,
            "base_url": base_url,
            "entity": product,
            "extra": extra,
        }

    # 3. Category page: /category/<slug>
    if clean_path.startswith("/category/"):
        slug = clean_path[len("/category/"):].split("/")[0]
        if slug == "all":
            title = _format_title("جميع المنتجات والأقسام", store_name, seo_cfg.default_title_template)
            desc = "تصفح جميع منتجات العناية بالبشرة والمكياج والعطور والمكملات والأزياء وقارن أفضل عروض المتاجر الشريكة."
            canonical = build_canonical_url(base_url, "/category/all")
            breadcrumbs = [("الرئيسية", "/"), ("جميع المنتجات", "/category/all")]
            return {
                "found": True,
                "status_code": 200,
                "page_type": "category",
                "object_id": "all",
                "path": "/category/all",
                "title": title,
                "description": desc,
                "robots": site_robots_prefix or "index, follow",
                "canonical": canonical,
                "og_type": "website",
                "og_image": default_og_image,
                "schemas": [
                    {"@context": "https://schema.org", "@type": "CollectionPage", "name": "جميع المنتجات", "url": canonical, "description": desc},
                    _breadcrumb_schema(base_url, breadcrumbs),
                ],
                "seo_cfg": seo_cfg,
                "store": store,
                "base_url": base_url,
                "entity": None,
                "extra": {"breadcrumbs": breadcrumbs},
            }

        cat = Category.objects.filter(slug=slug, is_active=True).select_related("parent").first()
        if not cat:
            return {
                "found": False,
                "status_code": 404,
                "page_type": "category",
                "object_id": "",
                "path": clean_path,
                "title": f"القسم غير موجود | {store_name}",
                "description": "التصنيف المطلوب غير متاح.",
                "robots": "noindex, nofollow",
                "canonical": build_canonical_url(base_url, clean_path),
                "og_type": "website",
                "og_image": default_og_image,
                "schemas": [],
                "seo_cfg": seo_cfg,
                "store": store,
                "base_url": base_url,
                "entity": None,
                "extra": {},
            }
        raw_title = cat.seo_title or _format_title(cat.name, store_name, seo_cfg.default_title_template)
        raw_desc = cat.seo_description or cat.description or f"استكشف أفضل عروض ومنتجات {cat.name} وقارن الأسعار عبر المتاجر الشريكة الموثوقة."
        canonical = build_canonical_url(base_url, f"/category/{cat.slug}", cat.canonical_url)
        breadcrumbs = [("الرئيسية", "/")]
        if cat.parent:
            breadcrumbs.append((cat.parent.name, f"/category/{cat.parent.slug}"))
        breadcrumbs.append((cat.name, f"/category/{cat.slug}"))
        return {
            "found": True,
            "status_code": 200,
            "page_type": "category",
            "object_id": str(cat.pk),
            "path": f"/category/{cat.slug}",
            "title": _clean_text(raw_title, 200),
            "description": _clean_text(raw_desc, 165),
            "robots": site_robots_prefix or (cat.robots_directive or "index, follow"),
            "canonical": canonical,
            "og_type": "website",
            "og_image": default_og_image,
            "schemas": [
                {"@context": "https://schema.org", "@type": "CollectionPage", "name": cat.name, "url": canonical, "description": _clean_text(raw_desc, 250)},
                _breadcrumb_schema(base_url, breadcrumbs),
            ],
            "seo_cfg": seo_cfg,
            "store": store,
            "base_url": base_url,
            "entity": cat,
            "extra": {"breadcrumbs": breadcrumbs},
        }

    # 4. Brand page: /brand/<slug>
    if clean_path.startswith("/brand/"):
        slug = clean_path[len("/brand/"):].split("/")[0]
        brand = Brand.objects.filter(slug=slug, is_active=True).first()
        if not brand:
            return {
                "found": False,
                "status_code": 404,
                "page_type": "brand",
                "object_id": "",
                "path": clean_path,
                "title": f"العلامة التجارية غير موجودة | {store_name}",
                "description": "العلامة التجارية المطلوبة غير موجودة.",
                "robots": "noindex, nofollow",
                "canonical": build_canonical_url(base_url, clean_path),
                "og_type": "website",
                "og_image": default_og_image,
                "schemas": [],
                "seo_cfg": seo_cfg,
                "store": store,
                "base_url": base_url,
                "entity": None,
                "extra": {},
            }
        raw_title = brand.seo_title or _format_title(brand.name, store_name, seo_cfg.default_title_template)
        raw_desc = brand.seo_description or brand.description or f"منتجات وعروض {brand.name} الأصلية عبر المتاجر الشريكة المعتمدة."
        canonical = build_canonical_url(base_url, f"/brand/{brand.slug}", brand.canonical_url)
        breadcrumbs = [("الرئيسية", "/"), (brand.name, f"/brand/{brand.slug}")]
        return {
            "found": True,
            "status_code": 200,
            "page_type": "brand",
            "object_id": str(brand.pk),
            "path": f"/brand/{brand.slug}",
            "title": _clean_text(raw_title, 200),
            "description": _clean_text(raw_desc, 165),
            "robots": site_robots_prefix or (brand.robots_directive or "index, follow"),
            "canonical": canonical,
            "og_type": "website",
            "og_image": default_og_image,
            "schemas": [
                {"@context": "https://schema.org", "@type": "CollectionPage", "name": brand.name, "url": canonical, "description": _clean_text(raw_desc, 250)},
                _breadcrumb_schema(base_url, breadcrumbs),
            ],
            "seo_cfg": seo_cfg,
            "store": store,
            "base_url": base_url,
            "entity": brand,
            "extra": {"breadcrumbs": breadcrumbs},
        }

    # 5. Blog index: /blog
    if clean_path == "/blog":
        canonical = build_canonical_url(base_url, "/blog")
        title = _format_title("مجلة وأدلة الشراء", store_name, seo_cfg.default_title_template)
        desc = "مقالات إرشادية ومقارنات تساعدكِ على اختيار منتجات الجمال والعناية والعطور الأنسب لاحتياجاتك."
        breadcrumbs = [("الرئيسية", "/"), ("المقالات والأدلة", "/blog")]
        return {
            "found": True,
            "status_code": 200,
            "page_type": "article",
            "object_id": "blog-index",
            "path": "/blog",
            "title": title,
            "description": desc,
            "robots": site_robots_prefix or "index, follow",
            "canonical": canonical,
            "og_type": "website",
            "og_image": default_og_image,
            "schemas": [
                {"@context": "https://schema.org", "@type": "Blog", "name": title, "url": canonical, "description": desc},
                _breadcrumb_schema(base_url, breadcrumbs),
            ],
            "seo_cfg": seo_cfg,
            "store": store,
            "base_url": base_url,
            "entity": None,
            "extra": {"breadcrumbs": breadcrumbs},
        }

    # 6. Blog article: /blog/<slug>
    if clean_path.startswith("/blog/"):
        slug = clean_path[len("/blog/"):].split("/")[0]
        article = (
            BlogArticle.objects.filter(slug=slug, is_published=True)
            .select_related("category")
            .prefetch_related("related_products")
            .first()
        )
        if not article:
            return {
                "found": False,
                "status_code": 404,
                "page_type": "article",
                "object_id": "",
                "path": clean_path,
                "title": f"المقال غير موجود | {store_name}",
                "description": "المقال المطلوب غير متاح.",
                "robots": "noindex, nofollow",
                "canonical": build_canonical_url(base_url, clean_path),
                "og_type": "article",
                "og_image": default_og_image,
                "schemas": [],
                "seo_cfg": seo_cfg,
                "store": store,
                "base_url": base_url,
                "entity": None,
                "extra": {},
            }
        raw_title = article.seo_title or _format_title(article.title, store_name, seo_cfg.default_title_template)
        raw_desc = article.seo_description or article.excerpt or article.content
        canonical = build_canonical_url(base_url, f"/blog/{article.slug}", article.canonical_url)
        img_url = article.featured_image
        if img_url and not img_url.startswith("http"):
            img_url = build_canonical_url(base_url, img_url)
        breadcrumbs = [("الرئيسية", "/"), ("المقالات والأدلة", "/blog"), (article.title, f"/blog/{article.slug}")]
        article_schema: dict[str, Any] = {
            "@context": "https://schema.org",
            "@type": "BlogPosting",
            "headline": article.title,
            "description": _clean_text(raw_desc, 250),
            "url": canonical,
            "author": {"@type": "Person", "name": article.author_name or store_name},
            "publisher": {"@type": "Organization", "name": store_name},
            "datePublished": (article.published_at or article.created_at).isoformat(),
            "dateModified": article.updated_at.isoformat(),
        }
        if img_url:
            article_schema["image"] = [img_url]
        schemas: list[dict[str, Any]] = [article_schema, _breadcrumb_schema(base_url, breadcrumbs)]
        valid_faqs = [f for f in (article.faqs or []) if isinstance(f, dict) and f.get("question") and f.get("answer")]
        if valid_faqs:
            schemas.append({
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": str(f["question"]).strip(),
                        "acceptedAnswer": {"@type": "Answer", "text": str(f["answer"]).strip()},
                    }
                    for f in valid_faqs
                ],
            })
        return {
            "found": True,
            "status_code": 200,
            "page_type": "article",
            "object_id": str(article.pk),
            "path": f"/blog/{article.slug}",
            "title": _clean_text(raw_title, 200),
            "description": _clean_text(raw_desc, 165),
            "robots": site_robots_prefix or (article.robots_directive or "index, follow"),
            "canonical": canonical,
            "og_type": "article",
            "og_image": img_url or default_og_image,
            "schemas": schemas,
            "seo_cfg": seo_cfg,
            "store": store,
            "base_url": base_url,
            "entity": article,
            "extra": {"breadcrumbs": breadcrumbs},
        }

    # 7. Static & Landing Pages: /pages/<slug> or /landing/<slug> or built-in info routes
    builtin_info = {
        "/about": ("عن منصة رَوْنَق للجمال", "تعرّف على منصة رَوْنَق لمقارنة عروض الجمال والعطور والمكملات والأزياء عبر المتاجر الشريكة."),
        "/customer-care": ("خدمة العملاء والمساعدة", "إجابات حول طريقة مقارنة الأسعار والشراء عبر المتاجر الشريكة وسياسات الطلبات."),
        "/affiliate-disclosure": ("الإفصاح عن روابط التسويق بالعمولة", "شفافية كاملة حول طبيعة التسويق بالعمولة وآلية عمل روابط المتاجر الشريكة في منصة رَوْنَق."),
    }
    if clean_path in builtin_info:
        b_title, b_desc = builtin_info[clean_path]
        canonical = build_canonical_url(base_url, clean_path)
        breadcrumbs = [("الرئيسية", "/"), (b_title, clean_path)]
        return {
            "found": True,
            "status_code": 200,
            "page_type": "static",
            "object_id": clean_path.strip("/"),
            "path": clean_path,
            "title": _format_title(b_title, store_name, seo_cfg.default_title_template),
            "description": b_desc,
            "robots": site_robots_prefix or "index, follow",
            "canonical": canonical,
            "og_type": "website",
            "og_image": default_og_image,
            "schemas": [_breadcrumb_schema(base_url, breadcrumbs)],
            "seo_cfg": seo_cfg,
            "store": store,
            "base_url": base_url,
            "entity": None,
            "extra": {"breadcrumbs": breadcrumbs, "heading": b_title, "summary": b_desc},
        }

    if clean_path.startswith("/pages/") or clean_path.startswith("/landing/"):
        is_landing = clean_path.startswith("/landing/")
        prefix = "/landing/" if is_landing else "/pages/"
        slug = clean_path[len(prefix):].split("/")[0]
        static_page = StaticPage.objects.filter(slug=slug, is_published=True).first()
        if not static_page:
            return {
                "found": False,
                "status_code": 404,
                "page_type": "landing" if is_landing else "static",
                "object_id": "",
                "path": clean_path,
                "title": f"الصفحة غير موجودة | {store_name}",
                "description": "الصفحة المطلوبة غير متوفرة.",
                "robots": "noindex, nofollow",
                "canonical": build_canonical_url(base_url, clean_path),
                "og_type": "website",
                "og_image": default_og_image,
                "schemas": [],
                "seo_cfg": seo_cfg,
                "store": store,
                "base_url": base_url,
                "entity": None,
                "extra": {},
            }
        resolved_type = "landing" if (is_landing or static_page.page_type == StaticPage.PageType.LANDING) else "static"
        route_path = f"{prefix}{static_page.slug}"
        canonical = build_canonical_url(base_url, route_path, static_page.canonical_url)
        raw_title = static_page.meta_title or _format_title(static_page.title, store_name, seo_cfg.default_title_template)
        raw_desc = static_page.meta_description or static_page.content
        breadcrumbs = [("الرئيسية", "/"), (static_page.title, route_path)]
        return {
            "found": True,
            "status_code": 200,
            "page_type": resolved_type,
            "object_id": str(static_page.pk),
            "path": route_path,
            "title": _clean_text(raw_title, 200),
            "description": _clean_text(raw_desc, 165),
            "robots": site_robots_prefix or (static_page.robots_directive or "index, follow"),
            "canonical": canonical,
            "og_type": "website",
            "og_image": default_og_image,
            "schemas": [
                {"@context": "https://schema.org", "@type": "WebPage", "name": static_page.title, "url": canonical, "description": _clean_text(raw_desc, 250)},
                _breadcrumb_schema(base_url, breadcrumbs),
            ],
            "seo_cfg": seo_cfg,
            "store": store,
            "base_url": base_url,
            "entity": static_page,
            "extra": {"breadcrumbs": breadcrumbs},
        }

    # 8. Utility / Noindex routes
    utility_titles = {
        "/compare": "مقارنة المنتجات",
        "/wishlist": "قائمة الرغبات",
    }
    if clean_path in utility_titles:
        title = _format_title(utility_titles[clean_path], store_name, seo_cfg.default_title_template)
        return {
            "found": True,
            "status_code": 200,
            "page_type": "other",
            "object_id": clean_path.strip("/"),
            "path": clean_path,
            "title": title,
            "description": utility_titles[clean_path],
            "robots": "noindex, follow",
            "canonical": build_canonical_url(base_url, clean_path),
            "og_type": "website",
            "og_image": default_og_image,
            "schemas": [],
            "seo_cfg": seo_cfg,
            "store": store,
            "base_url": base_url,
            "entity": None,
            "extra": {},
        }

    # 9. Unknown route -> 404
    return {
        "found": False,
        "status_code": 404,
        "page_type": "other",
        "object_id": "",
        "path": clean_path,
        "title": f"الصفحة غير موجودة | {store_name}",
        "description": "الصفحة المطلوبة غير موجودة.",
        "robots": "noindex, nofollow",
        "canonical": build_canonical_url(base_url, clean_path),
        "og_type": "website",
        "og_image": default_og_image,
        "schemas": [],
        "seo_cfg": seo_cfg,
        "store": store,
        "base_url": base_url,
        "entity": None,
        "extra": {},
    }
