"""
catalog.views

Thin API views calling selectors.
Fully complies with django-architecture, django-orm-performance, and django-drf-api.
"""
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, filters, status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, Brand, Collection
from .selectors import (
    get_active_categories,
    get_category_tree,
    get_active_brands,
    get_active_collections,
    list_products,
    get_product_by_slug,
    get_search_suggestions,
    get_catalog_facets,
)
from .serializers import (
    CategorySerializer,
    CategoryTreeSerializer,
    BrandSerializer,
    CollectionSerializer,
    ProductListSerializer,
    ProductDetailSerializer,
)


class CategoryListView(generics.ListAPIView):
    """GET /api/v1/categories/ — flat list of active categories."""
    permission_classes = [AllowAny]
    serializer_class = CategorySerializer
    queryset = get_active_categories()


CACHE_KEY_CATEGORY_TREE = "jarir_category_tree"


class CategoryTreeView(generics.ListAPIView):
    """GET /api/v1/categories/tree/ — nested categories hierarchy with caching."""
    permission_classes = [AllowAny]
    serializer_class = CategoryTreeSerializer

    def get_queryset(self):
        return get_category_tree()

    def list(self, request, *args, **kwargs):
        from django.core.cache import cache
        cached = cache.get(CACHE_KEY_CATEGORY_TREE)
        if cached is not None:
            return Response(cached)
        response = super().list(request, *args, **kwargs)
        cache.set(CACHE_KEY_CATEGORY_TREE, response.data, 3600)
        return response


class BrandListView(generics.ListAPIView):
    """GET /api/v1/brands/?featured=1"""
    permission_classes = [AllowAny]
    serializer_class = BrandSerializer

    def get_queryset(self):
        featured_only = self.request.query_params.get("featured") in {"1", "true", "yes"}
        return get_active_brands(featured_only=featured_only)


class CollectionListView(generics.ListAPIView):
    """GET /api/v1/collections/"""
    permission_classes = [AllowAny]
    serializer_class = CollectionSerializer
    queryset = get_active_collections()


class ProductListView(generics.ListAPIView):
    """
    GET /api/v1/products/
    Query parameters:
    - category: slug
    - brand: slug or name
    - collection: slug
    - item_type: physical | book | digital | bundle
    - is_featured: 1 / 0
    - is_best_seller: 1 / 0
    - search: keyword
    - ordering: name | -created_at | rating_cache
    """
    permission_classes = [AllowAny]
    serializer_class = ProductListSerializer
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["created_at", "name", "rating_cache"]
    ordering = ["-created_at"]

    def get_queryset(self):
        params = self.request.query_params

        is_featured = None
        if "is_featured" in params:
            is_featured = params.get("is_featured") in {"1", "true", "yes"}

        is_best_seller = None
        if "is_best_seller" in params:
            is_best_seller = params.get("is_best_seller") in {"1", "true", "yes"}

        return list_products(
            category_slug=params.get("category"),
            brand_slug=params.get("brand"),
            collection_slug=params.get("collection"),
            item_type=params.get("item_type"),
            is_featured=is_featured,
            is_best_seller=is_best_seller,
            search_query=params.get("search"),
        )

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        rows = response.data.get("results") if isinstance(response.data, dict) else response.data
        rows = rows or []
        if rows:
            from affiliate.selectors import get_best_original_prices, get_offer_summaries
            product_ids = [row["id"] for row in rows]
            summaries = get_offer_summaries(product_ids)
            best_originals = get_best_original_prices(product_ids)
            for row in rows:
                summary = summaries.get(row["id"], {"best_price_sar": None, "offer_count": 0})
                row["affiliate_summary"] = {
                    "best_price_sar": str(summary["best_price_sar"]) if summary["best_price_sar"] is not None else None,
                    "offer_count": summary["offer_count"],
                }
                row["best_original_price_sar"] = best_originals.get(row["id"])
        return response


class ProductDetailView(APIView):
    """GET /api/v1/products/{slug}/"""
    permission_classes = [AllowAny]

    @extend_schema(responses={200: ProductDetailSerializer}, tags=["Catalog"])
    def get(self, request, slug):
        product = get_product_by_slug(slug)
        if not product:
            raise NotFound("المنتج غير موجود")
        serializer = ProductDetailSerializer(product, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class SearchSuggestView(APIView):
    """GET /api/v1/search/suggest/?q=iphone"""
    permission_classes = [AllowAny]

    @extend_schema(
        parameters=[OpenApiParameter("q", OpenApiTypes.STR, description="Search query")],
        responses={200: OpenApiTypes.OBJECT},
        tags=["Catalog"],
    )
    def get(self, request):
        query = request.query_params.get("q", "")
        suggestions = get_search_suggestions(query)
        products = suggestions.get("products", [])
        if products:
            from affiliate.selectors import get_best_original_prices, get_offer_summaries
            product_ids = [row["id"] for row in products]
            summaries = get_offer_summaries(product_ids)
            best_originals = get_best_original_prices(product_ids)
            for row in products:
                summary = summaries.get(row["id"], {"best_price_sar": None, "offer_count": 0})
                row["affiliate_summary"] = {
                    "best_price_sar": str(summary["best_price_sar"]) if summary["best_price_sar"] is not None else None,
                    "offer_count": summary["offer_count"],
                }
                row["best_original_price_sar"] = best_originals.get(row["id"])
        return Response(suggestions, status=status.HTTP_200_OK)


class CatalogFacetsView(APIView):
    """GET /api/v1/catalog/facets/?category=phones"""
    permission_classes = [AllowAny]

    @extend_schema(
        parameters=[
            OpenApiParameter("category", OpenApiTypes.STR),
            OpenApiParameter("brand", OpenApiTypes.STR),
        ],
        responses={200: OpenApiTypes.OBJECT},
        tags=["Catalog"],
    )
    def get(self, request):
        category_slug = request.query_params.get("category")
        brand_slug = request.query_params.get("brand")
        facets = get_catalog_facets(category_slug=category_slug, brand_slug=brand_slug)
        return Response(facets, status=status.HTTP_200_OK)
