"""Authenticated privacy requests for retained customer records."""
import secrets

from django.db import transaction
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

from orders.models import Order
from .models import Customer, saudi_phone_variants


class PdplDataExportView(APIView):
    authentication_classes = [TokenAuthentication, JWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: OpenApiTypes.OBJECT}, tags=["Customers"])
    def get(self, request):
        variants = saudi_phone_variants(request.user.username)
        customer = Customer.objects.filter(phone__in=variants).first()
        orders = Order.objects.filter(phone__in=variants).prefetch_related("items")
        orders_data = [
            {
                "number": order.number,
                "date": order.created_at.isoformat(),
                "total": str(order.total),
                "status": order.get_status_display(),
                "items": [
                    {"name": item.product_name, "qty": item.quantity, "price": str(item.unit_price)}
                    for item in order.items.all()
                ],
            }
            for order in orders
        ]
        return Response({
            "customer_profile": {
                "name": customer.name if customer else request.user.first_name,
                "phone": request.user.username,
                "registered_at": customer.created_at.isoformat() if customer else None,
            },
            "orders_count": len(orders_data),
            "orders": orders_data,
        })


class PdplDataErasureView(APIView):
    authentication_classes = [TokenAuthentication, JWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={200: OpenApiTypes.OBJECT}, tags=["Customers"])
    @transaction.atomic
    def post(self, request):
        phone = request.user.username
        variants = saudi_phone_variants(phone)
        customer = Customer.objects.filter(phone__in=variants).first()
        anonymized_name = f"عميل مجهول #{secrets.randbelow(100_000)}"
        anonymized_phone = f"+9665{secrets.randbelow(100_000_000):08d}"

        if customer:
            customer.name = anonymized_name
            customer.phone = anonymized_phone
            customer.save(update_fields=["name", "phone"])

        Order.objects.filter(phone__in=variants).update(
            customer_name=anonymized_name,
            phone=anonymized_phone,
            address_text="تم حذف العنوان بناءً على طلب صاحب البيانات",
            landmark="",
        )
        request.user.username = anonymized_phone
        request.user.first_name = "مجهول"
        request.user.is_active = False
        request.user.save(update_fields=["username", "first_name", "is_active"])
        return Response({"detail": "تمت معالجة طلب محو البيانات الشخصية."})
