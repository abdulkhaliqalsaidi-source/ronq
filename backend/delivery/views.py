from rest_framework import generics, status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from orders.models import Order
from .models import Shipment, Zone, YemenDeliveryZone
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
