from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import TradeInDeviceModel
from .serializers import (
    TradeInDeviceModelSerializer,
    TradeInEstimateInputSerializer,
    TradeInQuoteSerializer,
)
from .services import create_trade_in_quote


class TradeInDeviceModelListView(generics.ListAPIView):
    """GET /api/v1/trade-in/models/?brand=apple"""
    permission_classes = [AllowAny]
    serializer_class = TradeInDeviceModelSerializer

    def get_queryset(self):
        qs = TradeInDeviceModel.objects.filter(is_active=True).select_related("brand")
        brand = self.request.query_params.get("brand")
        if brand:
            qs = qs.filter(brand__slug=brand)
        return qs


class TradeInEstimateView(APIView):
    """
    POST /api/v1/trade-in/estimate/
    Computes real-time exchange quote value.
    """
    permission_classes = [AllowAny]
    throttle_classes = []
    throttle_classes = []

    def post(self, request):
        serializer = TradeInEstimateInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            quote = create_trade_in_quote(
                customer_phone=data["customer_phone"],
                model_id=data["model_id"],
                screen_condition=data["screen_condition"],
                body_condition=data["body_condition"],
            )
            return Response(TradeInQuoteSerializer(quote).data, status=status.HTTP_201_CREATED)
        except Exception as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
