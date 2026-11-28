from django.urls import path
from .views import (
    BrandListView,
    CatalogFacetsView,
    CategoryListView,
    CategoryTreeView,
    CollectionListView,
    ProductDetailView,
    ProductListView,
    SearchSuggestView,
)

urlpatterns = [
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("categories/tree/", CategoryTreeView.as_view(), name="category-tree"),
    path("brands/", BrandListView.as_view(), name="brand-list"),
    path("collections/", CollectionListView.as_view(), name="collection-list"),
    path("products/", ProductListView.as_view(), name="product-list"),
    path("products/<slug:slug>/", ProductDetailView.as_view(), name="product-detail"),
    path("search/suggest/", SearchSuggestView.as_view(), name="search-suggest"),
    path("catalog/facets/", CatalogFacetsView.as_view(), name="catalog-facets"),
]
