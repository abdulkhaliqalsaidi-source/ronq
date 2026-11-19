"""
orders.views

Throttling:
- CreateOrderView: "order_create" scope (10/min per IP)
- TrackOrderView: "order_track" scope (20/min per IP)
- PaymentProofUploadView: "payment_proof" scope (5/min per IP)

Security: TrackOrderView requires BOTH order number and phone — 
returns 404 if either is wrong to prevent enumeration (Spec §5 rule 8).
"""
import io
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.throttling import AnonRateThrottle
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.conf import settings
from django.core.files.base import ContentFile
from django.shortcuts import get_object_or_404

from .models import Order
from .serializers import CreateOrderSerializer, OrderSerializer, TrackOrderSerializer
from payments.models import PaymentMethod, PaymentProof
from customers.models import normalize_international_phone, saudi_phone_variants


class OrderCreateThrottle(AnonRateThrottle):
    scope = "order_create"


class OrderTrackThrottle(AnonRateThrottle):
    scope = "order_track"


class PaymentProofThrottle(AnonRateThrottle):
    scope = "payment_proof"


class CreateOrderView(APIView):
    """POST /api/v1/orders/ — create a guest order."""

    throttle_classes = [OrderCreateThrottle]

    def post(self, request):
        serializer = CreateOrderSerializer(data=request.data)
        if serializer.is_valid():
            order = serializer.save()
            return Response(
                OrderSerializer(order).data,
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TrackOrderView(APIView):
    """
    POST /api/v1/orders/track/
    Body: {number, phone}
    Returns order status or 404 (never reveals if number exists without phone).
    """

    throttle_classes = [OrderTrackThrottle]

    def post(self, request):
        serializer = TrackOrderSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        number = serializer.validated_data["number"]
        phone = serializer.validated_data["phone"]

        try:
            order = (
                Order.objects
                .select_related("zone", "payment_method")
                .prefetch_related("items")
                .get(number=number, phone__in=saudi_phone_variants(phone))
            )
        except Order.DoesNotExist:
            # Return 404 regardless of which field was wrong — prevents enumeration
            return Response(
                {"detail": "لا يوجد طلب بهذه البيانات"},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(OrderSerializer(order).data)


class PaymentProofUploadView(APIView):
    """
    POST /api/v1/orders/{number}/payment-proof/
    Multipart: reference_number (optional), receipt_image (optional)

    Security checklist:
    ✅ File type verified via Pillow (not just extension)
    ✅ File re-encoded to strip malicious content
    ✅ File size capped at MAX_UPLOAD_SIZE_BYTES
    ✅ Only wallet orders accepted
    ✅ No overwrite if proof already confirmed
    """

    throttle_classes = [PaymentProofThrottle]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, number: str):
        phone = request.data.get("phone", "").strip()
        if not phone:
            return Response(
                {"detail": "رقم الهاتف مطلوب للتحقق من هوية صاحب الطلب"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            phone = normalize_international_phone(phone, country_code="SA")
            order = Order.objects.get(number=number, phone__in=saudi_phone_variants(phone))
        except (Order.DoesNotExist, DjangoValidationError):
            return Response(
                {"detail": "الطلب غير موجود أو بيانات الهاتف غير متطابقة"},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Only wallet payments require proof
        if order.payment_method.type != PaymentMethod.Type.WALLET:
            return Response(
                {"detail": "هذا الطلب لا يتطلب إثبات دفع"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Don't overwrite already-confirmed proof
        if hasattr(order, "payment_proof") and order.payment_proof.status == PaymentProof.Status.CONFIRMED:
            return Response(
                {"detail": "تم تأكيد دفع هذا الطلب مسبقاً"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        reference_number = request.data.get("reference_number", "")
        receipt_image = request.FILES.get("receipt_image")

        proof_data = {
            "order": order,
            "method": order.payment_method,
            "reference_number": reference_number,
        }

        if receipt_image:
            # Security: validate and re-encode image
            validated_image = self._validate_and_reencode_image(receipt_image)
            if validated_image is None:
                return Response(
                    {"detail": "الملف المرفوع ليس صورة صالحة أو تجاوز الحجم الأقصى"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            proof_data["receipt_image"] = validated_image

        proof, created = PaymentProof.objects.update_or_create(
            order=order,
            defaults=proof_data,
        )

        return Response(
            {"detail": "تم رفع إثبات الدفع بنجاح", "status": proof.status},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def _validate_and_reencode_image(self, upload):
        """
        Re-encode uploaded receipt image via Pillow.
        Returns ContentFile (WebP) with a randomized UUID filename or None if invalid.
        """
        max_bytes = getattr(settings, "MAX_UPLOAD_SIZE_BYTES", 3 * 1024 * 1024)
        if upload.size > max_bytes:
            return None

        try:
            import uuid
            from PIL import Image
            img_data = upload.read()
            img = Image.open(io.BytesIO(img_data))
            img.verify()  # Validate headers
            img = Image.open(io.BytesIO(img_data))  # Re-open after verify
            img = img.convert("RGB")
            # Cap receipt image at 1200px wide
            if img.width > 1200:
                ratio = 1200 / img.width
                img = img.resize((1200, int(img.height * ratio)), Image.LANCZOS)
            output = io.BytesIO()
            img.save(output, format="WEBP", quality=80)
            output.seek(0)
            filename = f"proof_{uuid.uuid4().hex}.webp"
            return ContentFile(output.read(), name=filename)
        except Exception:
            return None


class OrderInvoiceDetailView(APIView):
    """
    GET /api/v1/orders/{number}/invoice/
    Returns ZATCA Phase 1 Simplified Tax Invoice data and Base64 QR code.
    """
    permission_classes = [rest_framework.permissions.AllowAny] if "rest_framework" in globals() else []

    def get(self, request, number: str):
        from .zatca import generate_zatca_tlv_base64, generate_zatca_phase2_ubl_xml
        order = get_object_or_404(Order, number=number)

        seller_name = "مكتبة جرير - شركة جرير للتسويق"
        vat_number = "310000000000003"
        inv_time = (order.created_at or timezone.now()).isoformat()

        if order.country_code == "YE":
            return Response({
                "order_number": order.number,
                "invoice_type": "فاتورة تجارية مبسطة (Simplified Commercial Invoice)",
                "seller_name": seller_name,
                "vat_registration_number": "غير خاضع لضريبة القيمة المضافة (0% VAT - تصدير لليمن)",
                "created_at": inv_time,
                "subtotal": order.subtotal,
                "discount_amount": order.discount_amount,
                "coupon_code": order.coupon_code,
                "vat_rate": "0%",
                "vat_amount": order.vat_amount,
                "delivery_fee": order.delivery_fee,
                "total": order.total,
                "payment_status": order.payment_status,
                "notes": "شحن دولي إلى الجمهورية اليمنية عبر DHL / Aramex — الرسوم الجمركية إن وجدت يتحملها المستلم",
                "items": [
                    {
                        "product_name": item.product_name,
                        "unit_price": item.unit_price,
                        "quantity": item.quantity,
                        "line_total": item.line_total,
                    }
                    for item in order.items.all()
                ],
            }, status=status.HTTP_200_OK)

        tlv_b64 = generate_zatca_tlv_base64(
            seller_name=seller_name,
            vat_number=vat_number,
            timestamp_iso=inv_time,
            total_amount=f"{order.total:.2f}",
            vat_amount=f"{order.vat_amount:.2f}",
        )

        phase2_data = generate_zatca_phase2_ubl_xml(order)

        return Response({
            "order_number": order.number,
            "invoice_type": "فاتورة ضريبية مبسطة (Simplified Tax Invoice)",
            "seller_name": seller_name,
            "vat_registration_number": vat_number,
            "created_at": inv_time,
            "subtotal": order.subtotal,
            "discount_amount": order.discount_amount,
            "coupon_code": order.coupon_code,
            "vat_rate": "15%",
            "vat_amount": order.vat_amount,
            "delivery_fee": order.delivery_fee,
            "total": order.total,
            "payment_status": order.payment_status,
            "zatca_qr_base64": tlv_b64,
            "zatca_phase2": {
                "uuid": phase2_data["invoice_uuid"],
                "hash": phase2_data["invoice_hash"],
                "previous_hash": phase2_data["previous_invoice_hash"],
                "signature": phase2_data["digital_signature"],
                "qr_phase2_base64": phase2_data["qr_phase2_base64"],
            },
            "items": [
                {
                    "product_name": item.product_name,
                    "unit_price": item.unit_price,
                    "quantity": item.quantity,
                    "line_total": item.line_total,
                }
                for item in order.items.all()
            ],
        }, status=status.HTTP_200_OK)


class OrderInvoicePdfView(APIView):
    """
    GET /api/v1/orders/{number}/invoice/pdf/
    Generates and streams ZATCA compliant PDF tax invoice (or simplified Yemen commercial invoice).
    """
    def get(self, request, number: str):
        from django.http import HttpResponse
        order = get_object_or_404(Order, number=number)

        if order.country_code == "YE":
            from .invoice_ye import generate_yemen_invoice_pdf
            pdf_bytes = generate_yemen_invoice_pdf(order)
            filename = f"jarir-invoice-{order.number}-ye.pdf"
        else:
            from .zatca import generate_order_invoice_pdf
            pdf_bytes = generate_order_invoice_pdf(order)
            filename = f"jarir-invoice-{order.number}.pdf"

        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


class OrderConfirmPickupView(APIView):
    """
    POST /api/v1/orders/{number}/confirm-pickup/
    Payload: {"pickup_pin": "123456"}
    Validates PIN and confirms branch pickup handover.
    """
    permission_classes = [rest_framework.permissions.AllowAny] if "rest_framework" in globals() else []

    def post(self, request, number: str):
        order = get_object_or_404(Order, number=number)
        pin = request.data.get("pickup_pin", "")
        from .services import confirm_order_pickup
        try:
            confirmed_order = confirm_order_pickup(order=order, pickup_pin=pin, changed_by=request.user if request.user.is_authenticated else None)
            return Response({
                "detail": "تم تأكيد استلام الطلب من المعرض بنجاح",
                "order_number": confirmed_order.number,
                "status": confirmed_order.status,
                "picked_up_at": confirmed_order.picked_up_at,
            }, status=status.HTTP_200_OK)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)


class OrderScanSerialView(APIView):
    """
    POST /api/v1/orders/{number}/scan-serial/
    Payload: {"order_item_id": 12, "serial_number": "358912345678901"}
    Attaches IMEI or serial number to an order item.
    """
    permission_classes = [rest_framework.permissions.AllowAny] if "rest_framework" in globals() else []

    def post(self, request, number: str):
        order = get_object_or_404(Order, number=number)
        item_id = request.data.get("order_item_id")
        serial = request.data.get("serial_number", "").strip()

        if not item_id or not serial:
            return Response({"detail": "معرّف البند والرقم التسلسلي مطلوبان"}, status=status.HTTP_400_BAD_REQUEST)

        from .services import record_order_item_serial
        try:
            record = record_order_item_serial(
                order_item_id=item_id,
                serial_number=serial,
                scanned_by=request.user if request.user.is_authenticated else None,
            )
            return Response({
                "detail": "تم تسجيل الرقم التسلسلي بنجاح",
                "serial_number": record.serial_number,
                "scanned_at": record.scanned_at,
            }, status=status.HTTP_201_CREATED)
        except Exception as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)


