from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from customers.models import saudi_phone_variants
from orders.models import Order
from .models import ReturnRequest
from .serializers import (
    CreateReturnRequestSerializer,
    ReturnRequestDetailSerializer,
)
from .services import submit_return_request


class ReturnRequestCreateView(APIView):
    """
    POST /api/v1/returns/request/
    Submits a new return request with customer phone verification.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CreateReturnRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        order = (
            Order.objects.filter(
                number=data["order_number"],
                phone__in=saudi_phone_variants(data["phone"]),
            )
            .first()
        )
        if not order:
            return Response({"detail": "الطلب غير موجود أو بيانات الهاتف غير متطابقة"}, status=status.HTTP_404_NOT_FOUND)

        try:
            rma = submit_return_request(
                order=order,
                reason=data["reason"],
                items_data=data["items"],
                refund_method=data["refund_method"],
                customer_notes=data["customer_notes"],
            )
            return Response(ReturnRequestDetailSerializer(rma).data, status=status.HTTP_201_CREATED)
        except Exception as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)


class ReturnRequestDetailView(APIView):
    """
    GET /api/v1/returns/{number}/
    """
    permission_classes = [AllowAny]

    def get(self, request, number: str):
        rma = get_object_or_404(ReturnRequest, number=number)
        return Response(ReturnRequestDetailSerializer(rma).data, status=status.HTTP_200_OK)
