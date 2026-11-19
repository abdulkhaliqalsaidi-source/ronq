from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from customers.models import Customer, saudi_phone_variants
from .models import JarirDiscountCard
from .serializers import JarirDiscountCardSerializer
from .services import issue_or_get_jdc


class JarirDiscountCardView(APIView):
    """
    GET /api/v1/loyalty/card/?phone=0501234567
    POST /api/v1/loyalty/card/issue/
    """
    permission_classes = [AllowAny]

    def get(self, request):
        phone = request.query_params.get("phone", "")
        if not phone:
            return Response({"detail": "رقم الجوال مطلوب للاستعلام عن البطاقة"}, status=status.HTTP_400_BAD_REQUEST)

        card = JarirDiscountCard.objects.filter(customer__phone__in=saudi_phone_variants(phone)).first()
        if not card:
            return Response({"detail": "لا توجد بطاقة خصم جرير مسجلة لهذا الرقم"}, status=status.HTTP_404_NOT_FOUND)

        return Response(JarirDiscountCardSerializer(card).data, status=status.HTTP_200_OK)

    def post(self, request):
        phone = request.data.get("phone", "").strip()
        name = request.data.get("name", "عميل جرير").strip()
        if not phone:
            return Response({"detail": "رقم الجوال مطلوب لإصدار البطاقة"}, status=status.HTTP_400_BAD_REQUEST)

        customer, _ = Customer.get_or_create_by_phone(phone=phone, name=name)
        card = issue_or_get_jdc(customer)
        return Response(JarirDiscountCardSerializer(card).data, status=status.HTTP_201_CREATED)
