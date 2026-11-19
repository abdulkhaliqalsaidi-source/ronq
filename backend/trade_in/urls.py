from django.urls import path
from .views import TradeInDeviceModelListView, TradeInEstimateView

urlpatterns = [
    path("trade-in/models/", TradeInDeviceModelListView.as_view(), name="trade-in-models"),
    path("trade-in/estimate/", TradeInEstimateView.as_view(), name="trade-in-estimate"),
]
