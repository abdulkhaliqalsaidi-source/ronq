from django.urls import path
from .views import (
    BankBinCheckView,
    BankBinPromotionListView,
    CouponPreviewView,
)

urlpatterns = [
    path("promotions/coupon/preview/", CouponPreviewView.as_view(), name="promotions-coupon-preview"),
    path("promotions/coupons/preview/", CouponPreviewView.as_view(), name="promotions-coupons-preview"),
    path("promotions/bank-promotions/", BankBinPromotionListView.as_view(), name="promotions-bank-promotions"),
    path("promotions/bank-promotions/check/", BankBinCheckView.as_view(), name="promotions-bank-check"),
]
