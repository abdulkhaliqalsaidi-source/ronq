from django.urls import path
from .views import (
    DispatchShipmentView,
    NearestBranchesView,
    OrderShipmentTrackView,
    YemenDeliveryZoneListView,
    ZoneListView,
)

urlpatterns = [
    path("delivery-zones/", ZoneListView.as_view(), name="delivery-zone-list"),
    path("delivery-zones/yemen/", YemenDeliveryZoneListView.as_view(), name="yemen-delivery-zone-list"),
    path("branches/nearest/", NearestBranchesView.as_view(), name="branches-nearest"),
    path("orders/<str:number>/dispatch/", DispatchShipmentView.as_view(), name="order-dispatch-shipment"),
    path("orders/<str:number>/track-shipment/", OrderShipmentTrackView.as_view(), name="order-track-shipment"),
]
