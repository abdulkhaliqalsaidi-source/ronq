"""
catalog.services

Write operations and beauty storefront catalog/CMS enrichment workflows.
Complies with django-architecture & django-orm-performance guidelines:
- Explicit Python type hints
- Atomic database transactions
- Eager loading via select_related
"""
from __future__ import annotations

from django.core.cache import cache
from django.db import transaction

from affiliate.selectors import get_offer_summaries
from catalog.models import Brand, Category, Collection, Product
from catalog.signals import CACHE_KEY_CATEGORY_TREE
from core.models import HeroBanner, PromoBanner


ROOT_CATEGORIES_EN: dict[str, str] = {
    "skincare": "Skincare",
    "makeup": "Makeup",
    "perfumes": "Perfumes & Oud",
    "haircare": "Haircare",
    "supplements": "Supplements",
    "fashion": "Fashion",
    "accessories": "Accessories",
    "baby-kids": "Baby & Maternity",
}

FEATURED_ROOT_SLUGS: set[str] = {
    "skincare",
    "makeup",
    "perfumes",
    "haircare",
    "supplements",
    "fashion",
    "accessories",
    "baby-kids",
}

SUBCATEGORIES_DATA: list[dict] = [
    {"slug": "face-care", "name": "العناية بالوجه", "name_en": "Face Care", "parent": "skincare", "sort_order": 1},
    {"slug": "body-care", "name": "العناية بالجسم", "name_en": "Body Care", "parent": "skincare", "sort_order": 2},
    {"slug": "sun-protection", "name": "الحماية من الشمس", "name_en": "Sun Protection", "parent": "skincare", "sort_order": 3},
    {"slug": "face-makeup", "name": "مكياج الوجه", "name_en": "Face Makeup", "parent": "makeup", "sort_order": 1},
    {"slug": "lip-makeup", "name": "مكياج الشفاه", "name_en": "Lip Makeup", "parent": "makeup", "sort_order": 2},
    {"slug": "eye-makeup", "name": "مكياج العيون", "name_en": "Eye Makeup", "parent": "makeup", "sort_order": 3},
    {"slug": "women-perfumes", "name": "عطور نسائية", "name_en": "Women Perfumes", "parent": "perfumes", "sort_order": 1},
    {"slug": "men-perfumes", "name": "عطور رجالية", "name_en": "Men Perfumes", "parent": "perfumes", "sort_order": 2},
    {"slug": "oud-incense", "name": "عود وبخور", "name_en": "Oud & Incense", "parent": "perfumes", "sort_order": 3},
    {"slug": "shampoo-conditioner", "name": "شامبو وبلسم", "name_en": "Shampoo & Conditioner", "parent": "haircare", "sort_order": 1},
    {"slug": "hair-styling", "name": "تصفيف الشعر", "name_en": "Hair Styling", "parent": "haircare", "sort_order": 2},
    {"slug": "hair-treatments", "name": "علاجات الشعر", "name_en": "Hair Treatments", "parent": "haircare", "sort_order": 3},
    {"slug": "vitamins", "name": "فيتامينات ومعادن", "name_en": "Vitamins & Minerals", "parent": "supplements", "sort_order": 1},
    {"slug": "protein", "name": "بروتين وطاقة", "name_en": "Protein & Energy", "parent": "supplements", "sort_order": 2},
    {"slug": "weight-management", "name": "إدارة الوزن", "name_en": "Weight Management", "parent": "supplements", "sort_order": 3},
    {"slug": "women-fashion", "name": "أزياء نسائية", "name_en": "Women Fashion", "parent": "fashion", "sort_order": 1},
    {"slug": "men-fashion", "name": "أزياء رجالية", "name_en": "Men Fashion", "parent": "fashion", "sort_order": 2},
    {"slug": "modest-wear", "name": "الأزياء المحتشمة", "name_en": "Modest Wear", "parent": "fashion", "sort_order": 3},
    {"slug": "bags", "name": "حقائب", "name_en": "Bags", "parent": "accessories", "sort_order": 1},
    {"slug": "jewelry", "name": "مجوهرات", "name_en": "Jewelry", "parent": "accessories", "sort_order": 2},
    {"slug": "watches", "name": "ساعات", "name_en": "Watches", "parent": "accessories", "sort_order": 3},
    {"slug": "baby-care", "name": "عناية بالطفل", "name_en": "Baby Care", "parent": "baby-kids", "sort_order": 1},
    {"slug": "baby-clothing", "name": "ملابس أطفال", "name_en": "Baby Clothing", "parent": "baby-kids", "sort_order": 2},
    {"slug": "maternity-health", "name": "صحة الأم", "name_en": "Maternity Health", "parent": "baby-kids", "sort_order": 3},
]

BRANDS_SEED: list[dict] = [
    {"name": "سيفورا", "name_en": "Sephora", "slug": "sephora", "logo": "/assets/beauty/brands/sephora.svg", "is_featured": True, "sort_order": 1, "aliases": ("سيفورا", "sephora")},
    {"name": "آي هيرب", "name_en": "iHerb", "slug": "iherb", "logo": "/assets/beauty/brands/iherb.svg", "is_featured": True, "sort_order": 2, "aliases": ("آي هيرب", "اي هيرب", "iherb")},
    {"name": "غولدن سنت", "name_en": "Golden Scent", "slug": "golden-scent", "logo": "/assets/beauty/brands/golden-scent.svg", "is_featured": True, "sort_order": 3, "aliases": ("غولدن سنت", "جولدن سنت", "golden scent")},
    {"name": "نامشي", "name_en": "Namshi", "slug": "namshi", "logo": "/assets/beauty/brands/namshi.svg", "is_featured": True, "sort_order": 4, "aliases": ("نامشي", "namshi")},
    {"name": "لوريال", "name_en": "L'Oréal", "slug": "loreal", "logo": "/assets/beauty/brands/loreal.svg", "is_featured": True, "sort_order": 5, "aliases": ("لوريال", "loreal", "l'oreal")},
    {"name": "ماك", "name_en": "MAC Cosmetics", "slug": "mac", "logo": "/assets/beauty/brands/mac.svg", "is_featured": True, "sort_order": 6, "aliases": ("ماك", "mac")},
    {"name": "ديور", "name_en": "Dior", "slug": "dior", "logo": "/assets/beauty/brands/dior.svg", "is_featured": True, "sort_order": 7, "aliases": ("ديور", "dior")},
    {"name": "شانيل", "name_en": "Chanel", "slug": "chanel", "logo": "/assets/beauty/brands/chanel.svg", "is_featured": True, "sort_order": 8, "aliases": ("شانيل", "chanel")},
    {"name": "نيفيا", "name_en": "Nivea", "slug": "nivea", "logo": "/assets/beauty/brands/nivea.svg", "is_featured": True, "sort_order": 9, "aliases": ("نيفيا", "nivea")},
    {"name": "لاروش بوزيه", "name_en": "La Roche-Posay", "slug": "la-roche-posay", "logo": "/assets/beauty/brands/la-roche-posay.svg", "is_featured": True, "sort_order": 10, "aliases": ("لاروش", "لا روش", "la roche-posay")},
    {"name": "سيتافيل", "name_en": "Cetaphil", "slug": "cetaphil", "logo": "/assets/beauty/brands/cetaphil.svg", "is_featured": True, "sort_order": 11, "aliases": ("سيتافيل", "cetaphil")},
    {"name": "ماي بروتين", "name_en": "Myprotein", "slug": "myprotein", "logo": "/assets/beauty/brands/myprotein.svg", "is_featured": True, "sort_order": 12, "aliases": ("ماي بروتين", "myprotein")},
    {"name": "هودا بيوتي", "name_en": "Huda Beauty", "slug": "huda-beauty", "logo": "/assets/beauty/brands/huda-beauty.svg", "is_featured": True, "sort_order": 13, "aliases": ("هودا بيوتي", "هدى بيوتي", "huda beauty")},
    {"name": "نارس", "name_en": "NARS", "slug": "nars", "logo": "/assets/beauty/brands/nars.svg", "is_featured": True, "sort_order": 14, "aliases": ("نارس", "nars")},
    {"name": "شارلوت تيلبوري", "name_en": "Charlotte Tilbury", "slug": "charlotte-tilbury", "logo": "/assets/beauty/brands/charlotte-tilbury.svg", "is_featured": True, "sort_order": 15, "aliases": ("شارلوت", "تيلبوري", "charlotte tilbury")},
    {"name": "فلورمار", "name_en": "Flormar", "slug": "flormar", "logo": "/assets/beauty/brands/flormar.svg", "is_featured": False, "sort_order": 16, "aliases": ("فلورمار", "flormar")},
]

PRODUCT_NAME_EN: dict[str, str] = {
    "la-roche-posay-vit-c-serum-30ml": "La Roche-Posay Pure Vitamin C10 Serum 30ml",
    "cetaphil-gentle-cleanser-500ml": "Cetaphil Gentle Skin Cleanser 500ml",
    "cetaphil-moisturising-cream-250ml": "Cetaphil Moisturising Cream 250ml",
    "lrp-anthelios-spf50-50ml": "La Roche-Posay Anthelios UVMUNE 400 Invisible Fluid SPF50+ 50ml",
    "nivea-cocoa-butter-body-lotion-400ml": "Nivea Cocoa Butter Body Lotion 400ml",
    "huda-beauty-glowish-foundation-30ml": "Huda Beauty GloWish Luminous Foundation 30ml",
    "nars-natural-radiant-foundation-30ml": "NARS Natural Radiant Longwear Foundation 30ml",
    "charlotte-tilbury-matte-revolution-lipstick": "Charlotte Tilbury Matte Revolution Lipstick 3.5g",
    "mac-matte-lipstick-ruby-woo": "MAC Matte Lipstick Ruby Woo 3g",
    "loreal-volume-expert-mascara": "L'Oréal Volume Million Lashes Mascara",
    "chanel-no5-edp-100ml": "Chanel N°5 Eau de Parfum 100ml",
    "dior-jadore-edp-100ml": "Dior J'adore Eau de Parfum 100ml",
    "dior-sauvage-edt-100ml": "Dior Sauvage Eau de Toilette 100ml",
    "royal-amber-oud-incense-50g": "Royal Amber Oud Arabic Incense 50g",
    "loreal-absolut-repair-shampoo-300ml": "L'Oréal Serie Expert Absolut Repair Shampoo 300ml",
    "loreal-extraordinary-oil-serum-100ml": "L'Oréal Extraordinary Oil Hair Serum 100ml",
    "vitamin-c-1000mg-zinc-60caps": "Vitamin C 1000mg with Zinc 60 Capsules",
    "vitamin-d3-5000iu-k2-60caps": "Vitamin D3 5000 IU + K2 60 Capsules",
    "myprotein-impact-whey-chocolate-1kg": "Myprotein Impact Whey Protein Chocolate 1kg",
    "green-tea-extract-slimming-90caps": "Green Tea Extract Slimming Capsules 90 Caps",
    "namshi-silky-evening-dress-burgundy": "Silky Evening Dress in Burgundy",
    "namshi-formal-abaya-embroidered-black": "Formal Abaya with Embroidered Collar - Black",
    "namshi-cotton-polo-cream": "Cotton Polo Shirt in Cream",
    "namshi-leather-handbag-camel": "Leather Handbag in Camel",
    "namshi-gold-stainless-steel-jewelry-set": "Gold Stainless Steel Jewelry Set",
    "cetaphil-baby-gentle-wash-230ml": "Cetaphil Baby Gentle Wash & Shampoo 230ml",
}

FEATURED_PRODUCT_SLUGS: set[str] = {
    "la-roche-posay-vit-c-serum-30ml",
    "lrp-anthelios-spf50-50ml",
    "huda-beauty-glowish-foundation-30ml",
    "charlotte-tilbury-matte-revolution-lipstick",
    "chanel-no5-edp-100ml",
    "dior-sauvage-edt-100ml",
    "vitamin-c-1000mg-zinc-60caps",
    "namshi-formal-abaya-embroidered-black",
}

BESTSELLER_PRODUCT_SLUGS: set[str] = {
    "cetaphil-gentle-cleanser-500ml",
    "cetaphil-moisturising-cream-250ml",
    "mac-matte-lipstick-ruby-woo",
    "loreal-volume-expert-mascara",
    "dior-jadore-edp-100ml",
    "loreal-absolut-repair-shampoo-300ml",
    "myprotein-impact-whey-chocolate-1kg",
    "namshi-leather-handbag-camel",
    "cetaphil-baby-gentle-wash-230ml",
}


def _match_subcategory_slug(product: Product) -> str | None:
    """Determine refined beauty subcategory slug for an active product."""
    name = (product.name or "").lower()
    cat_slug = product.category.slug if product.category else ""
    root_slug = product.category.parent.slug if (product.category and product.category.parent) else cat_slug

    if root_slug == "skincare":
        if any(k in name for k in ("شمس", "spf", "واقي")):
            return "sun-protection"
        if any(k in name for k in ("جسم", "لوشن", "زبدة")):
            return "body-care"
        return "face-care"
    if root_slug == "makeup":
        if any(k in name for k in ("شفاه", "روج")):
            return "lip-makeup"
        if any(k in name for k in ("ماسكارا", "عيون", "كحل", "آيلاينر")):
            return "eye-makeup"
        return "face-makeup"
    if root_slug == "perfumes":
        if any(k in name for k in ("عود", "بخور", "عنبر")):
            return "oud-incense"
        if "رجالي" in name:
            return "men-perfumes"
        return "women-perfumes"
    if root_slug == "haircare":
        if any(k in name for k in ("سيروم", "زيت", "علاج")):
            return "hair-treatments"
        if any(k in name for k in ("تصفيف", "سبراي")):
            return "hair-styling"
        return "shampoo-conditioner"
    if root_slug == "supplements":
        if any(k in name for k in ("بروتين", "واي", "طاقة")):
            return "protein"
        if any(k in name for k in ("تخسيس", "وزن", "شاي أخضر")):
            return "weight-management"
        return "vitamins"
    if root_slug == "fashion":
        if any(k in name for k in ("عباءة", "محتشمة", "طرحة")):
            return "modest-wear"
        if any(k in name for k in ("رجالي", "بولو")):
            return "men-fashion"
        return "women-fashion"
    if root_slug == "accessories":
        if any(k in name for k in ("مجوهرات", "طقم", "سوار", "خاتم")):
            return "jewelry"
        if "ساعة" in name:
            return "watches"
        return "bags"
    if root_slug == "baby-kids":
        return "baby-care"
    return None


def _build_default_description(product: Product, category_name: str, brand_name: str | None) -> str:
    """Create structured Arabic description for beauty products without copy."""
    parts = [product.name]
    if brand_name:
        parts.append(f"من العلامة التجارية المعتمدة {brand_name}")
    if category_name:
        parts.append(f"ضمن قسم {category_name}")
    parts.append("يمكن مقارنة عروض المتاجر الشريكة في السعودية والخليج لهذا المنتج عند توفرها.")
    return " ".join(parts)


@transaction.atomic
def enrich_storefront_catalog() -> dict[str, int]:
    """
    Populate beauty categories, brands, English names, and showcase metadata
    strictly within the affiliate price-comparison architecture.
    """
    # 1. Enrich root categories with English titles & featured flags
    root_categories: dict[str, Category] = {}
    for cat in Category.objects.filter(is_active=True, parent__isnull=True):
        if cat.slug in ROOT_CATEGORIES_EN:
            cat.name_en = ROOT_CATEGORIES_EN[cat.slug]
            cat.is_featured = cat.slug in FEATURED_ROOT_SLUGS
            cat.save(update_fields=["name_en", "is_featured"])
            root_categories[cat.slug] = cat

    # 2. Upsert beauty subcategories
    subcategories: dict[str, Category] = {}
    for sub in SUBCATEGORIES_DATA:
        parent_cat = root_categories.get(sub["parent"])
        if not parent_cat:
            continue
        sub_obj, _ = Category.objects.update_or_create(
            slug=sub["slug"],
            defaults={
                "name": sub["name"],
                "name_en": sub["name_en"],
                "parent": parent_cat,
                "is_active": True,
                "is_featured": False,
                "sort_order": sub["sort_order"],
            },
        )
        subcategories[sub["slug"]] = sub_obj

    # 3. Upsert beauty brands
    brands_by_slug: dict[str, Brand] = {}
    for item in BRANDS_SEED:
        brand_obj, _ = Brand.objects.update_or_create(
            slug=item["slug"],
            defaults={
                "name": item["name"],
                "name_en": item["name_en"],
                "logo": item["logo"],
                "is_featured": item["is_featured"],
                "is_active": True,
                "sort_order": item["sort_order"],
            },
        )
        brands_by_slug[item["slug"]] = brand_obj

    # 4. Deactivate orphaned items tied to disabled categories
    Product.objects.filter(is_active=True, category__is_active=False).update(is_active=False)

    updated_products = 0
    for product in Product.objects.filter(is_active=True).select_related("category", "category__parent", "brand"):
        changed = False
        name_lower = (product.name or "").casefold()
        attr_brand = str((product.attributes or {}).get("_brand", "")).casefold()

        if not product.brand:
            for b_seed in BRANDS_SEED:
                if any(alias.casefold() in name_lower or alias.casefold() == attr_brand for alias in b_seed["aliases"]):
                    product.brand = brands_by_slug[b_seed["slug"]]
                    changed = True
                    break

        sub_slug = _match_subcategory_slug(product)
        if sub_slug and sub_slug in subcategories and product.category_id != subcategories[sub_slug].id:
            product.category = subcategories[sub_slug]
            changed = True

        en_name = PRODUCT_NAME_EN.get(product.slug)
        if en_name and product.name_en != en_name:
            product.name_en = en_name
            changed = True

        if not (product.description or "").strip():
            cat_label = product.category.name if product.category else ""
            brand_label = product.brand.name if product.brand else None
            product.description = _build_default_description(product, cat_label, brand_label)
            changed = True

        want_featured = product.slug in FEATURED_PRODUCT_SLUGS
        want_best_seller = product.slug in BESTSELLER_PRODUCT_SLUGS
        if product.is_featured != want_featured:
            product.is_featured = want_featured
            changed = True
        if product.is_best_seller != want_best_seller:
            product.is_best_seller = want_best_seller
            changed = True

        if changed:
            product.save()
            updated_products += 1

    # 5. Rebuild curated collections strictly for products with active, fresh offers
    weekly_col, _ = Collection.objects.update_or_create(
        slug="weekly-deals",
        defaults={"name": "عروض الأسبوع", "name_en": "Weekly Deals", "is_active": True, "sort_order": 1},
    )
    weekly_product_ids = list(Product.objects.filter(is_active=True, is_featured=True).values_list("id", flat=True))
    weekly_summaries = get_offer_summaries(weekly_product_ids)
    weekly_col.products.set([
        product_id for product_id, summary in weekly_summaries.items()
        if summary["offer_count"] > 0
    ])

    best_col, _ = Collection.objects.update_or_create(
        slug="best-sellers",
        defaults={"name": "الأكثر رواجاً", "name_en": "Trending Beauty", "is_active": True, "sort_order": 2},
    )
    popular_product_ids = list(Product.objects.filter(is_active=True, is_best_seller=True).values_list("id", flat=True))
    popular_summaries = get_offer_summaries(popular_product_ids)
    best_col.products.set([
        product_id for product_id, summary in popular_summaries.items()
        if summary["offer_count"] > 0
    ])

    cache.delete(CACHE_KEY_CATEGORY_TREE)

    return {
        "root_categories": len(root_categories),
        "subcategories": len(subcategories),
        "brands": len(brands_by_slug),
        "updated_products": updated_products,
        "hero_banners": HeroBanner.objects.filter(is_active=True).count(),
        "promo_banners": PromoBanner.objects.filter(is_active=True).count(),
        "reviews_created": 0,
    }
