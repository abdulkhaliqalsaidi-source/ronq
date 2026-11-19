from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser
from drf_spectacular.utils import extend_schema, OpenApiParameter

from .selectors import (
    get_executive_overview,
    get_zatca_vat_report,
    get_low_stock_report,
)
from .serializers import (
    ExecutiveOverviewResponseSerializer,
    VatReportFilterSerializer,
    LowStockFilterSerializer,
)


class ExecutiveOverviewView(APIView):
    """
    Returns high-level business KPIs, order funnels, fulfillment distribution,
    and top-performing items for leadership and operations dashboards.
    """
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Executive Dashboard Overview",
        description="Returns real-time sales KPIs, AOV, VAT, fulfillment mix, and top-selling products.",
        responses={200: ExecutiveOverviewResponseSerializer},
    )
    def get(self, request, *args, **kwargs):
        data = get_executive_overview()
        serializer = ExecutiveOverviewResponseSerializer(data)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ZatcaVatReportView(APIView):
    """
    Generates standard ZATCA VAT declaration reconciliation reports.
    Computes output VAT from sales and input VAT deductions from credit notes/refunds.
    """
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="ZATCA VAT Tax Return Report",
        description="Calculates gross taxable sales, 15% VAT output, and returns/credit-note deductions.",
        parameters=[
            OpenApiParameter("start_date", str, description="ISO datetime start filter"),
            OpenApiParameter("end_date", str, description="ISO datetime end filter"),
        ],
    )
    def get(self, request, *args, **kwargs):
        filter_serializer = VatReportFilterSerializer(data=request.query_params)
        if not filter_serializer.is_valid():
            return Response(
                {"error": {"code": "invalid_parameters", "message": "معايير التصفية غير صالحة", "details": filter_serializer.errors}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        start_date = filter_serializer.validated_data.get("start_date")
        end_date = filter_serializer.validated_data.get("end_date")
        data = get_zatca_vat_report(start_date=start_date, end_date=end_date)
        return Response(data, status=status.HTTP_200_OK)


class LowStockReportView(APIView):
    """
    Returns inventory items with quantity at or below the warning threshold,
    as well as completely exhausted (out-of-stock) inventory items.
    """
    permission_classes = [IsAdminUser]

    @extend_schema(
        summary="Low & Out-of-Stock Inventory Report",
        description="Lists items requiring warehouse replenishment or branch redistribution.",
        parameters=[
            OpenApiParameter("threshold", int, description="Stock warning threshold (default 10)"),
        ],
    )
    def get(self, request, *args, **kwargs):
        filter_serializer = LowStockFilterSerializer(data=request.query_params)
        if not filter_serializer.is_valid():
            return Response(
                {"error": {"code": "invalid_parameters", "message": "معايير التصفية غير صالحة", "details": filter_serializer.errors}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        threshold = filter_serializer.validated_data.get("threshold", 10)
        data = get_low_stock_report(threshold=threshold)
        return Response(data, status=status.HTTP_200_OK)
