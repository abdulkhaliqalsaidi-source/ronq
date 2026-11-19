from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import StoreBranch
from customers.models import Customer, saudi_phone_variants
from .models import RepairTicket
from .serializers import CreateRepairTicketSerializer, RepairTicketSerializer


class CreateRepairTicketView(APIView):
    """
    POST /api/v1/repairs/tickets/
    Registers a new repair or warranty maintenance request.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CreateRepairTicketSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        customer, _ = Customer.get_or_create_by_phone(
            phone=data["customer_phone"],
            name=data["customer_name"],
        )

        branch = None
        if data.get("branch_id"):
            branch = StoreBranch.objects.filter(pk=data["branch_id"], is_active=True).first()

        ticket = RepairTicket.objects.create(
            customer=customer,
            device_name=data["device_name"],
            serial_imei=data["serial_imei"],
            fault_description=data["fault_description"],
            branch=branch,
            is_covered_under_warranty=data["is_covered_under_warranty"],
            status=RepairTicket.Status.RECEIVED,
        )
        return Response(RepairTicketSerializer(ticket).data, status=status.HTTP_201_CREATED)


class TrackRepairTicketView(APIView):
    """
    GET /api/v1/repairs/track/?ticket=CARE-ABC123&phone=0501234567
    """
    permission_classes = [AllowAny]

    def get(self, request):
        ticket_number = request.query_params.get("ticket", "").strip()
        phone = request.query_params.get("phone", "").strip()

        if not ticket_number or not phone:
            return Response({"detail": "رقم التذكرة ورقم الجوال مطلوبان للاستعلام"}, status=status.HTTP_400_BAD_REQUEST)

        ticket = (
            RepairTicket.objects.filter(
                ticket_number=ticket_number,
                customer__phone__in=saudi_phone_variants(phone),
            )
            .first()
        )
        if not ticket:
            return Response({"detail": "تذكرة الصيانة غير موجودة أو بيانات الجوال غير متطابقة"}, status=status.HTTP_404_NOT_FOUND)

        return Response(RepairTicketSerializer(ticket).data, status=status.HTTP_200_OK)
