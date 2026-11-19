"""
catalog.views

Thin API views calling selectors.
Fully complies with django-architecture, django-orm-performance, and django-drf-api.
"""
from decimal import Decimal, InvalidOperation
import csv
import io
from django.http import HttpResponse
from django.db import transaction
from rest_framework import generics, filters, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, Product, Brand, Collection
from .selectors import (
    get_active_categories,
    get_category_tree,
    get_active_brands,
    get_active_collections,
    list_products,
    get_product_by_slug,
    get_active_bundles,
    get_bundle_by_slug,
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
    ProductBundleSerializer,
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
    - in_stock: 1
    - min_price / max_price: decimal
    - search: keyword
    - ordering: price | -price | name | -created_at
    """
    permission_classes = [AllowAny]
    serializer_class = ProductListSerializer
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["price", "created_at", "name", "rating_cache"]
    ordering = ["-created_at"]

    def get_queryset(self):
        params = self.request.query_params

        # Parse price filters
        min_price = None
        max_price = None
        for key, attr in (("min_price", "min_price"), ("max_price", "max_price")):
            val = params.get(key)
            if val not in (None, ""):
                try:
                    dec_val = Decimal(val)
                    if attr == "min_price":
                        min_price = dec_val
                    else:
                        max_price = dec_val
                except InvalidOperation:
                    raise ValidationError({key: "أدخل قيمة سعرية صحيحة"})

        is_featured = None
        if "is_featured" in params:
            is_featured = params.get("is_featured") in {"1", "true", "yes"}

        is_best_seller = None
        if "is_best_seller" in params:
            is_best_seller = params.get("is_best_seller") in {"1", "true", "yes"}

        in_stock_only = params.get("in_stock") in {"1", "true", "yes"}

        return list_products(
            category_slug=params.get("category"),
            brand_slug=params.get("brand"),
            collection_slug=params.get("collection"),
            item_type=params.get("item_type"),
            is_featured=is_featured,
            is_best_seller=is_best_seller,
            in_stock_only=in_stock_only,
            min_price=min_price,
            max_price=max_price,
            search_query=params.get("search"),
        )


class ProductDetailView(APIView):
    """GET /api/v1/products/{slug}/"""
    permission_classes = [AllowAny]

    def get(self, request, slug):
        product = get_product_by_slug(slug)
        if not product:
            raise NotFound("المنتج غير موجود")
        serializer = ProductDetailSerializer(product, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class SearchSuggestView(APIView):
    """GET /api/v1/search/suggest/?q=iphone"""
    permission_classes = [AllowAny]

    def get(self, request):
        query = request.query_params.get("q", "")
        suggestions = get_search_suggestions(query)
        return Response(suggestions, status=status.HTTP_200_OK)


class CatalogFacetsView(APIView):
    """GET /api/v1/catalog/facets/?category=phones"""
    permission_classes = [AllowAny]

    def get(self, request):
        category_slug = request.query_params.get("category")
        brand_slug = request.query_params.get("brand")
        facets = get_catalog_facets(category_slug=category_slug, brand_slug=brand_slug)
        return Response(facets, status=status.HTTP_200_OK)


class BundleListView(generics.ListAPIView):
    """GET /api/v1/bundles/ — list of active money-saving bundles."""
    permission_classes = [AllowAny]
    serializer_class = ProductBundleSerializer
    queryset = get_active_bundles()


class BundleDetailView(APIView):
    """GET /api/v1/bundles/{slug}/"""
    permission_classes = [AllowAny]

    def get(self, request, slug):
        bundle = get_bundle_by_slug(slug)
        if not bundle:
            raise NotFound("الحزمة غير موجودة")
        serializer = ProductBundleSerializer(bundle, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class ProductBulkExportView(APIView):
    """
    GET /api/v1/catalog/bulk/export/
    Streams a CSV file containing all products with SKU, title, price, stock, category, brand.
    """
    permission_classes = [IsAdminUser]

    def get(self, request):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="jarir_products_catalog.csv"'
        response.write('\ufeff')  # UTF-8 BOM for Excel Arabic compatibility

        writer = csv.writer(response)
        writer.writerow(["id", "sku", "name", "name_en", "category", "brand", "price", "stock_quantity", "is_active"])

        products = Product.objects.select_related("category", "brand").order_by("id")
        for p in products:
            writer.writerow([
                p.id,
                p.sku,
                p.name,
                p.name_en or "",
                p.category.name if p.category else "",
                p.brand.name if p.brand else "",
                p.price,
                p.stock_quantity,
                p.is_active,
            ])
        return response


class ProductBulkImportView(APIView):
    """
    POST /api/v1/catalog/bulk/import/
    Updates stock and prices from uploaded CSV file.
    """
    permission_classes = [IsAdminUser]

    def post(self, request):
        file_obj = request.FILES.get("file")
        if not file_obj:
            return Response({"detail": "ملف CSV مطلوب للرفع"}, status=status.HTTP_400_BAD_REQUEST)

        decoded_file = file_obj.read().decode("utf-8-sig")
        io_string = io.StringIO(decoded_file)
        reader = csv.DictReader(io_string)

        updated_count = 0
        with transaction.atomic():
            for row in reader:
                sku = row.get("sku") or row.get("SKU")
                if not sku:
                    continue
                product = Product.objects.filter(sku=sku).first()
                if not product:
                    continue
                if "price" in row and row["price"]:
                    product.price = Decimal(row["price"])
                if "stock_quantity" in row and row["stock_quantity"]:
                    product.stock_quantity = int(row["stock_quantity"])
                product.save(update_fields=["price", "stock_quantity"])
                updated_count += 1

        return Response({"detail": f"تم تحديث {updated_count} منتج بنجاح", "updated": updated_count}, status=status.HTTP_200_OK)


