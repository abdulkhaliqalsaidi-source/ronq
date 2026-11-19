from django.urls import path
from .views import (
    BrandListView,
    BundleDetailView,
    BundleListView,
    CatalogFacetsView,
    CategoryListView,
    CategoryTreeView,
    CollectionListView,
    ProductDetailView,
    ProductListView,
    ProductBulkExportView,
    ProductBulkImportView,
    SearchSuggestView,
)

urlpatterns = [
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("categories/tree/", CategoryTreeView.as_view(), name="category-tree"),
    path("brands/", BrandListView.as_view(), name="brand-list"),
    path("collections/", CollectionListView.as_view(), name="collection-list"),
    path("catalog/bulk/export/", ProductBulkExportView.as_view(), name="catalog-bulk-export"),
    path("catalog/bulk/import/", ProductBulkImportView.as_view(), name="catalog-bulk-import"),
    path("products/", ProductListView.as_view(), name="product-list"),
    path("products/<slug:slug>/", ProductDetailView.as_view(), name="product-detail"),
    path("search/suggest/", SearchSuggestView.as_view(), name="search-suggest"),
    path("catalog/facets/", CatalogFacetsView.as_view(), name="catalog-facets"),
    path("bundles/", BundleListView.as_view(), name="bundle-list"),
    path("bundles/<slug:slug>/", BundleDetailView.as_view(), name="bundle-detail"),
]
