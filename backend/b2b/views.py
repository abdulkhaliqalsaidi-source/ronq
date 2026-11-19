from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import B2BQuoteRequest, CorporateClient
from .serializers import B2BQuoteRequestSerializer, SubmitB2BRFQSerializer


class SubmitB2BRFQView(APIView):
    """
    POST /api/v1/b2b/rfq/
    Submits a bulk corporate quotation request.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SubmitB2BRFQSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        client, _ = CorporateClient.objects.get_or_create(
            cr_number=data["cr_number"],
            defaults={
                "company_name": data["company_name"],
                "vat_number": data["vat_number"],
                "contact_name": data["contact_name"],
                "email": data["email"],
                "phone": data["phone"],
                "city": data["city"],
            },
        )

        quote = B2BQuoteRequest.objects.create(
            client=client,
            project_title=data.get("project_title", ""),
            requested_items=data["requested_items"],
            status=B2BQuoteRequest.Status.PENDING,
        )
        return Response(B2BQuoteRequestSerializer(quote).data, status=status.HTTP_201_CREATED)


class RetrieveB2BRFQView(APIView):
    """
    GET /api/v1/b2b/rfq/{rfq_number}/
    """
    permission_classes = [AllowAny]

    def get(self, request, rfq_number: str):
        quote = get_object_or_404(B2BQuoteRequest, rfq_number=rfq_number)
        return Response(B2BQuoteRequestSerializer(quote).data, status=status.HTTP_200_OK)
