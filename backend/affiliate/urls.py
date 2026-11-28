from django.urls import path
from .views import ProductOffersView, PublicAffiliateStoreListView

urlpatterns = [
    path("products/<slug:product_slug>/offers/", ProductOffersView.as_view(), name="product-offers"),
    path("affiliate/stores/", PublicAffiliateStoreListView.as_view(), name="affiliate-stores"),
]
