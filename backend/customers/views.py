"""Phone OTP sign-in and authenticated customer account endpoints."""
import json
import secrets
from datetime import timedelta
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from orders.models import Order
from orders.serializers import OrderSerializer
from .models import Customer, PhoneLoginChallenge, normalize_international_phone, normalize_saudi_phone, saudi_phone_variants


class OtpRequestThrottle(AnonRateThrottle):
    scope = "otp_request"


class OtpVerifyThrottle(AnonRateThrottle):
    scope = "otp_verify"


class PhoneInputSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)
    country_code = serializers.CharField(max_length=2, required=False, default="SA")

    def validate(self, attrs):
        phone = attrs.get("phone")
        country = attrs.get("country_code", "SA")
        try:
            attrs["phone"] = normalize_international_phone(phone, country_code=country)
            return attrs
        except Exception as exc:
            raise serializers.ValidationError({"phone": str(exc)}) from exc


class PhoneCodeInputSerializer(PhoneInputSerializer):
    code = serializers.RegexField(r"^\d{6}$", error_messages={"invalid": "أدخل رمز التحقق المكوّن من 6 أرقام"})


def send_phone_code(phone: str, code: str, ttl_seconds: int) -> None:
    """Send via a simple JSON SMS gateway contract configured by the merchant."""
    endpoint = getattr(settings, "OTP_SMS_API_URL", "")
    token = getattr(settings, "OTP_SMS_API_TOKEN", "")
    if not endpoint or not token:
        raise RuntimeError("لم تُضبط خدمة الرسائل النصية للمتجر")

    payload = json.dumps({
        "to": phone,
        "message": f"رمز الدخول إلى المتجر: {code}. صالح لمدة {max(1, (ttl_seconds + 59) // 60)} دقائق.",
    }).encode("utf-8")
    request = Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:
            if response.status < 200 or response.status >= 300:
                raise RuntimeError("تعذّر إرسال رمز التحقق")
    except (HTTPError, URLError, TimeoutError) as exc:
        raise RuntimeError("تعذّر الاتصال بخدمة الرسائل النصية") from exc


class PhoneCodeRequestView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [OtpRequestThrottle]

    def post(self, request):
        serializer = PhoneInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data["phone"]
        now = timezone.now()

        recent_count = PhoneLoginChallenge.objects.filter(
            phone=phone, created_at__gte=now - timedelta(hours=1)
        ).count()
        if recent_count >= 5:
            return Response({"detail": "تجاوزت عدد طلبات الرمز. حاول بعد ساعة."}, status=status.HTTP_429_TOO_MANY_REQUESTS)

        code = f"{secrets.randbelow(1_000_000):06d}"
        ttl = max(60, int(getattr(settings, "OTP_CODE_TTL_SECONDS", 300)))
        sms_api_url = getattr(settings, "OTP_SMS_API_URL", "")
        is_dev_or_test = settings.DEBUG or not sms_api_url

        if not is_dev_or_test:
            try:
                send_phone_code(phone, code, ttl)
            except RuntimeError as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        PhoneLoginChallenge.objects.filter(phone=phone, used_at__isnull=True).update(used_at=now)
        PhoneLoginChallenge.objects.create(
            phone=phone,
            code_hash=make_password(code),
            expires_at=now + timedelta(seconds=ttl),
        )
        payload = {"detail": "أرسلنا رمز التحقق إلى جوالك.", "expires_in": ttl}
        if is_dev_or_test:
            payload["debug_code"] = code
        return Response(payload, status=status.HTTP_200_OK)


class PhoneCodeVerifyView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [OtpVerifyThrottle]

    @transaction.atomic
    def post(self, request):
        serializer = PhoneCodeInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data["phone"]
        code = serializer.validated_data["code"]
        challenge = (
            PhoneLoginChallenge.objects.select_for_update()
            .filter(phone=phone, used_at__isnull=True)
            .order_by("-created_at")
            .first()
        )
        if not challenge or challenge.is_expired or challenge.attempts >= 5:
            return Response({"detail": "انتهت صلاحية الرمز. اطلب رمزاً جديداً."}, status=status.HTTP_400_BAD_REQUEST)

        challenge.attempts += 1
        if not check_password(code, challenge.code_hash):
            challenge.save(update_fields=["attempts"])
            return Response({"detail": "رمز التحقق غير صحيح."}, status=status.HTTP_400_BAD_REQUEST)

        challenge.used_at = timezone.now()
        challenge.save(update_fields=["attempts", "used_at"])
        customer = Customer.objects.filter(phone__in=saudi_phone_variants(phone)).first()
        User = get_user_model()
        user, _ = User.objects.get_or_create(
            username=phone,
            defaults={"first_name": customer.name[:150] if customer else ""},
        )
        token, _ = Token.objects.get_or_create(user=user)
        from rest_framework_simplejwt.tokens import RefreshToken
        jwt_refresh = RefreshToken.for_user(user)
        return Response({
            "token": token.key,
            "access": str(jwt_refresh.access_token),
            "refresh": str(jwt_refresh),
            "phone": phone,
            "name": customer.name if customer else user.first_name,
        })


from rest_framework_simplejwt.authentication import JWTAuthentication


class CustomerAccountView(APIView):
    authentication_classes = [TokenAuthentication, JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        phone = request.user.username
        customer = Customer.objects.filter(phone__in=saudi_phone_variants(phone)).first()
        return Response({
            "phone": phone,
            "name": customer.name if customer else request.user.first_name,
        })

    def patch(self, request):
        name = str(request.data.get("name", "")).strip()
        if not name or len(name) > 120:
            return Response({"name": "أدخل اسماً من 1 إلى 120 حرفاً."}, status=status.HTTP_400_BAD_REQUEST)
        request.user.first_name = name
        request.user.save(update_fields=["first_name"])
        phone = normalize_saudi_phone(request.user.username)
        customer = Customer.objects.filter(phone__in=saudi_phone_variants(phone)).first()
        if customer:
            customer.name = name
            customer.save(update_fields=["name"])
        else:
            Customer.objects.create(phone=phone, name=name)
        return Response({"phone": phone, "name": name})


class CustomerOrdersView(APIView):
    authentication_classes = [TokenAuthentication, JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        variants = saudi_phone_variants(request.user.username)
        orders = (
            Order.objects.filter(Q(phone__in=variants) | Q(customer__phone__in=variants))
            .select_related("zone", "payment_method")
            .prefetch_related("items")
            .distinct()
        )
        return Response(OrderSerializer(orders, many=True).data)


class CustomerLogoutView(APIView):
    authentication_classes = [TokenAuthentication, JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if hasattr(request.auth, "delete"):
            request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class PdplDataExportView(APIView):
    """
    GET /api/v1/customer/data-export/
    Saudi PDPL compliance: provides customer with full data package.
    """
    authentication_classes = [TokenAuthentication, JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        variants = saudi_phone_variants(request.user.username)
        customer = Customer.objects.filter(phone__in=variants).first()
        orders = Order.objects.filter(phone__in=variants).prefetch_related("items")

        orders_data = [
            {
                "number": o.number,
                "date": o.created_at.isoformat(),
                "total": str(o.total),
                "status": o.get_status_display(),
                "items": [
                    {"name": item.product_name, "qty": item.quantity, "price": str(item.unit_price)}
                    for item in o.items.all()
                ],
            }
            for o in orders
        ]

        return Response({
            "compliance": "نظام حماية البيانات الشخصية السعودي (PDPL)",
            "customer_profile": {
                "name": customer.name if customer else request.user.first_name,
                "phone": request.user.username,
                "registered_at": customer.created_at.isoformat() if customer else None,
            },
            "orders_count": len(orders_data),
            "orders": orders_data,
        }, status=status.HTTP_200_OK)


class PdplDataErasureView(APIView):
    """
    POST /api/v1/customer/data-erasure/
    Saudi PDPL compliance: Right to be forgotten (anonymizes PII while retaining statutory financial records).
    """
    authentication_classes = [TokenAuthentication, JWTAuthentication]
    permission_classes = [IsAuthenticated]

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

        # Anonymize orders PII while keeping financial sums and tax info
        Order.objects.filter(phone__in=variants).update(
            customer_name=anonymized_name,
            phone=anonymized_phone,
            address_text="تم حذف العنوان بموجب نظام حماية البيانات الشخصية",
            landmark="",
        )

        request.user.username = anonymized_phone
        request.user.first_name = "مجهول"
        request.user.is_active = False
        request.user.save(update_fields=["username", "first_name", "is_active"])

        return Response({"detail": "تم مسح البيانات الشخصية ومجهلة الهوية بنجاح بموجب نظام PDPL."}, status=status.HTTP_200_OK)

