"""
catalog.selectors

All read queries for the catalog app.
Enforces select_related and prefetch_related to prevent N+1 queries.
"""
from __future__ import annotations
from decimal import Decimal
from typing import Optional
from django.db.models import QuerySet, Q
from .models import Category, Product, Brand, Collection, ProductBundle, WarrantyPlan


def get_active_categories() -> QuerySet[Category]:
    return (
        Category.objects.filter(is_active=True)
        .select_related("parent")
        .order_by("sort_order", "name")
    )


def get_category_tree() -> QuerySet[Category]:
    """Returns root categories with recursively prefetched children."""
    return (
        Category.objects.filter(is_active=True, parent__isnull=True)
        .prefetch_related("children", "children__children")
        .order_by("sort_order", "name")
    )


def get_active_brands(*, featured_only: bool = False) -> QuerySet[Brand]:
    qs = Brand.objects.filter(is_active=True)
    if featured_only:
        qs = qs.filter(is_featured=True)
    return qs.order_by("sort_order", "name")


def get_active_collections() -> QuerySet[Collection]:
    return Collection.objects.filter(is_active=True).prefetch_related("products").order_by("sort_order", "name")


def list_products(
    *,
    category_slug: Optional[str] = None,
    brand_slug: Optional[str] = None,
    collection_slug: Optional[str] = None,
    item_type: Optional[str] = None,
    is_featured: Optional[bool] = None,
    is_best_seller: Optional[bool] = None,
    in_stock_only: bool = False,
    min_price: Optional[Decimal] = None,
    max_price: Optional[Decimal] = None,
    search_query: Optional[str] = None,
) -> QuerySet[Product]:
    """
    Optimized catalog listing selector with relational filtering and search.
    """
    qs = (
        Product.objects.filter(is_active=True)
        .select_related("category", "brand", "tax_class")
        .prefetch_related("images")
    )

    if category_slug:
        # Match current category or subcategories
        qs = qs.filter(
            Q(category__slug=category_slug) | Q(category__parent__slug=category_slug)
        )

    if brand_slug:
        qs = qs.filter(
            Q(brand__slug=brand_slug) |
            Q(brand__name__iexact=brand_slug) |
            Q(brand__name_en__iexact=brand_slug)
        )

    if collection_slug:
        qs = qs.filter(collections__slug=collection_slug)

    if item_type:
        qs = qs.filter(item_type=item_type)

    if is_featured is not None:
        qs = qs.filter(is_featured=is_featured)

    if is_best_seller is not None:
        qs = qs.filter(is_best_seller=is_best_seller)

    if in_stock_only:
        qs = qs.filter(stock_quantity__gt=0)

    if min_price is not None:
        qs = qs.filter(price__gte=min_price)

    if max_price is not None:
        qs = qs.filter(price__lte=max_price)

    if search_query:
        query = search_query.strip()
        qs = qs.filter(
            Q(name__icontains=query)
            | Q(name_en__icontains=query)
            | Q(sku__iexact=query)
            | Q(barcode__iexact=query)
            | Q(description__icontains=query)
            | Q(book_details__author__icontains=query)
            | Q(book_details__isbn__iexact=query)
        ).distinct()

    return qs


def get_product_by_slug(slug: str) -> Optional[Product]:
    return (
        Product.objects.filter(is_active=True, slug=slug)
        .select_related("category", "brand", "tax_class", "book_details")
        .prefetch_related("images", "variants", "attribute_values__attribute")
        .first()
    )


def get_active_bundles() -> QuerySet[ProductBundle]:
    return (
        ProductBundle.objects.filter(is_active=True)
        .prefetch_related("items__product__images")
        .order_by("-created_at")
    )


def get_bundle_by_slug(slug: str) -> Optional[ProductBundle]:
    return (
        ProductBundle.objects.filter(is_active=True, slug=slug)
        .prefetch_related("items__product__images")
        .first()
    )


def get_search_suggestions(query: str) -> dict[str, list[dict]]:
    """Fast autocomplete suggestions for products, categories, and brands."""
    q = (query or "").strip()
    if not q or len(q) < 2:
        return {"products": [], "categories": [], "brands": []}

    products = (
        Product.objects.filter(is_active=True)
        .filter(Q(name__icontains=q) | Q(name_en__icontains=q) | Q(sku__icontains=q))
        .values("id", "name", "slug", "price", "rating_cache")[:5]
    )

    categories = (
        Category.objects.filter(is_active=True)
        .filter(Q(name__icontains=q) | Q(name_en__icontains=q))
        .values("id", "name", "slug")[:4]
    )

    brands = (
        Brand.objects.filter(is_active=True)
        .filter(Q(name__icontains=q) | Q(name_en__icontains=q))
        .values("id", "name", "slug")[:4]
    )

    return {
        "products": list(products),
        "categories": list(categories),
        "brands": list(brands),
    }


def get_catalog_facets(
    *,
    category_slug: Optional[str] = None,
    brand_slug: Optional[str] = None,
) -> dict:
    """Aggregates available filter facets for faceted navigation."""
    from django.db.models import Min, Max, Count

    base_qs = Product.objects.filter(is_active=True)
    if category_slug:
        base_qs = base_qs.filter(
            Q(category__slug=category_slug) | Q(category__parent__slug=category_slug)
        )
    if brand_slug:
        base_qs = base_qs.filter(brand__slug=brand_slug)

    # Brands facet
    brand_counts = (
        base_qs.filter(brand__isnull=False)
        .values("brand__id", "brand__name", "brand__slug")
        .annotate(total=Count("id"))
        .order_by("-total")
    )

    # Price stats
    price_stats = base_qs.aggregate(min_p=Min("price"), max_p=Max("price"))

    # Stock stats
    in_stock_count = base_qs.filter(stock_quantity__gt=0).count()
    total_count = base_qs.count()

    return {
        "brands": [
            {"id": b["brand__id"], "name": b["brand__name"], "slug": b["brand__slug"], "count": b["total"]}
            for b in brand_counts
        ],
        "price_range": {
            "min": float(price_stats["min_p"] or 0),
            "max": float(price_stats["max_p"] or 0),
        },
        "availability": {
            "in_stock": in_stock_count,
            "out_of_stock": max(0, total_count - in_stock_count),
            "total": total_count,
        },
    }

