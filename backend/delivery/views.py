from rest_framework import generics, status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from orders.models import Order
from .models import Shipment, Zone, YemenDeliveryZone
from .selectors import get_nearest_branches_with_stock
from .serializers import ZoneSerializer, YemenDeliveryZoneSerializer
from .services import create_shipment_for_order


class ZoneListView(generics.ListAPIView):
    """GET /api/v1/delivery-zones/?country=YE — active zones filtered by country."""
    permission_classes = [AllowAny]
    serializer_class = ZoneSerializer

    def get_queryset(self):
        qs = Zone.objects.filter(is_active=True, delivery_fee__isnull=False)
        country = self.request.query_params.get("country", "").strip().upper()
        if country:
            qs = qs.filter(country_code=country)
        return qs


class YemenDeliveryZoneListView(generics.ListAPIView):
    """GET /api/v1/delivery-zones/yemen/ — list active Yemen international shipping zones."""
    permission_classes = [AllowAny]
    serializer_class = YemenDeliveryZoneSerializer
    queryset = YemenDeliveryZone.objects.filter(is_active=True).order_by("fee_sar")


class NearestBranchesView(APIView):
    """
    GET /api/v1/branches/nearest/?lat=24.7136&lng=46.6753&product_id=12
    Returns branches sorted by Haversine distance with real-time branch inventory availability.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            lat = float(request.query_params.get("lat", 24.7136))
            lng = float(request.query_params.get("lng", 46.6753))
        except (ValueError, TypeError):
            return Response({"detail": "إحداثيات الموقع غير صالحة"}, status=status.HTTP_400_BAD_REQUEST)

        product_id = request.query_params.get("product_id")
        pid = int(product_id) if product_id and product_id.isdigit() else None

        branches = get_nearest_branches_with_stock(user_lat=lat, user_lng=lng, product_id=pid)
        return Response({"results": branches}, status=status.HTTP_200_OK)


class DispatchShipmentView(APIView):
    """
    POST /api/v1/orders/{order_number}/dispatch/
    Dispatches order via selected 3PL carrier (Aramex, SMSA, SPL).
    """
    permission_classes = [AllowAny]

    def post(self, request, number: str):
        order = Order.objects.filter(number=number).first()
        if not order:
            raise NotFound("الطلب غير موجود")

        carrier = request.data.get("carrier", "aramex")
        try:
            shipment = create_shipment_for_order(order=order, carrier_name=carrier)
            return Response({
                "carrier": shipment.carrier,
                "tracking_number": shipment.tracking_number,
                "label_url": shipment.label_url,
                "status": shipment.status,
            }, status=status.HTTP_201_CREATED)
        except Exception as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)


class OrderShipmentTrackView(APIView):
    """
    GET /api/v1/orders/{order_number}/track-shipment/
    Returns carrier tracking timeline.
    """
    permission_classes = [AllowAny]

    def get(self, request, number: str):
        shipment = Shipment.objects.filter(order__number=number).first()
        if not shipment:
            raise NotFound("لم يتم إصدار بوليصة شحن لهذا الطلب بعد")

        return Response({
            "carrier": shipment.get_carrier_display(),
            "tracking_number": shipment.tracking_number,
            "status": shipment.get_status_display(),
            "label_url": shipment.label_url,
            "events": shipment.tracking_events,
        }, status=status.HTTP_200_OK)
