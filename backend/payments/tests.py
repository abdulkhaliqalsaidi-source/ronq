import pytest
from decimal import Decimal
from rest_framework.test import APIClient
from catalog.models import Category, Product
from delivery.models import Zone
from orders.models import Order, OrderStatus
from orders.services import create_order
from payments.models import PaymentMethod, PaymentTransaction


@pytest.mark.django_db
class TestPayments:
    def setup_method(self):
        self.client = APIClient()
        self.cat = Category.objects.create(name="إلكترونيات", slug="electronics")
        self.prod = Product.objects.create(
            name="ساعة أبل الجيل العاشر",
            slug="apple-watch-10",
            category=self.cat,
            price=Decimal("1899.00"),
            stock_quantity=10,
        )
        self.zone = Zone.objects.create(name="الرياض", country_code="SA", delivery_fee=Decimal("25.00"), is_active=True)
        self.method_moyasar = PaymentMethod.objects.create(
            name="مدى / بطاقة ائتمانية",
            type=PaymentMethod.Type.MOYASAR,
            is_active=True,
        )
        self.order = create_order(
            customer_name="مشعل التميمي",
            phone="0501112233",
            country_code="SA",
            city="الرياض",
            region="الرياض",
            postal_code="12345",
            zone_id=self.zone.pk,
            address_text="حي الياسمين",
            landmark="",
            payment_method_id=self.method_moyasar.pk,
            items=[{"product_id": self.prod.pk, "quantity": 1}],
        )

    def test_initiate_checkout_payment(self):
        res = self.client.post("/api/v1/payments/checkout/", {
            "order_number": self.order.number,
            "phone": self.order.phone,
            "gateway": "moyasar",
            "return_url": "/checkout/success/",
        })
        assert res.status_code == 200
        assert "transaction_id" in res.data
        assert "redirect_url" in res.data

        tx = PaymentTransaction.objects.get(transaction_id=res.data["transaction_id"])
        assert tx.order == self.order
        assert tx.status == PaymentTransaction.Status.INITIATED

    def test_initiate_checkout_requires_order_phone_verification(self):
        for payload in (
            {"order_number": self.order.number, "gateway": "moyasar"},
            {"order_number": self.order.number, "phone": "+966500000000", "gateway": "moyasar"},
        ):
            response = self.client.post("/api/v1/payments/checkout/", payload)
            assert response.status_code == 404
        assert not PaymentTransaction.objects.filter(order=self.order).exists()

    def test_process_payment_webhook_confirms_order(self, settings):
        import hashlib
        import hmac
        import json

        settings.PAYMENT_WEBHOOK_SECRET = "test-webhook-secret-123"

        # 1. Initiate
        init_res = self.client.post("/api/v1/payments/checkout/", {
            "order_number": self.order.number,
            "phone": self.order.phone,
            "gateway": "moyasar",
        })
        tx_id = init_res.data["transaction_id"]

        payload = {
            "id": tx_id,
            "status": "paid",
            "amount": int(self.order.total * 100),
            "source": {"type": "mada"},
        }
        raw_body = json.dumps(payload).encode("utf-8")

        # 2a. Webhook without valid signature must be rejected (403)
        bad_res = self.client.post(
            "/api/v1/payments/webhook/moyasar/",
            data=raw_body,
            content_type="application/json",
            HTTP_X_WEBHOOK_SIGNATURE="invalid-sig",
        )
        assert bad_res.status_code == 403

        # 2b. Webhook with valid HMAC-SHA256 signature confirms order
        valid_sig = hmac.new(b"test-webhook-secret-123", raw_body, hashlib.sha256).hexdigest()
        webhook_res = self.client.post(
            "/api/v1/payments/webhook/moyasar/",
            data=raw_body,
            content_type="application/json",
            HTTP_X_WEBHOOK_SIGNATURE=valid_sig,
        )
        assert webhook_res.status_code == 200
        assert webhook_res.data["status"] == "paid"

        # 3. Check order updated and auto-confirmed
        self.order.refresh_from_db()
        assert self.order.payment_status == "paid"
        assert self.order.status == OrderStatus.CONFIRMED

    def test_webhook_fails_closed_in_prod_without_secret(self, settings):
        settings.DEBUG = False
        settings.ALLOW_MOCK_INTEGRATIONS = False
        settings.PAYMENT_WEBHOOK_SECRET = ""
        settings.MOYASAR_WEBHOOK_SECRET = ""
        res = self.client.post("/api/v1/payments/webhook/moyasar/", {"id": "moy_123", "status": "paid"}, format="json")
        assert res.status_code == 403

    def test_protected_receipt_stored_outside_public_media_and_requires_staff(self, tmp_path, settings):
        import io
        from PIL import Image
        from django.contrib.auth import get_user_model
        from django.core.files.uploadedfile import SimpleUploadedFile
        from admin_api.serializers import AdminPaymentProofSerializer
        from payments.models import PaymentProof

        settings.PROTECTED_MEDIA_ROOT = tmp_path / "protected"
        wallet_pm = PaymentMethod.objects.create(name="محفظة", type=PaymentMethod.Type.WALLET, is_active=True)
        wallet_order = create_order(
            customer_name="عميل",
            phone="0501112233",
            country_code="SA",
            city="الرياض",
            region="الرياض",
            postal_code="12345",
            zone_id=self.zone.pk,
            address_text="حي المروج",
            landmark="",
            payment_method_id=wallet_pm.pk,
            items=[{"product_id": self.prod.pk, "quantity": 1}],
        )
        buf = io.BytesIO()
        Image.new("RGB", (20, 20), color="red").save(buf, format="PNG")
        proof = PaymentProof.objects.create(
            order=wallet_order,
            method=wallet_pm,
            receipt_image=SimpleUploadedFile("r.png", buf.getvalue(), content_type="image/png"),
        )
        # File stored under PROTECTED_MEDIA_ROOT
        assert str(settings.PROTECTED_MEDIA_ROOT) in proof.receipt_image.path

        # Serializer points to protected endpoint
        serialized = AdminPaymentProofSerializer(proof).data
        assert serialized["receipt_image"] == f"/api/v1/payments/receipts/{proof.pk}/"

        # Anonymous access blocked; staff access succeeds
        assert self.client.get(serialized["receipt_image"]).status_code == 401
        staff = get_user_model().objects.create_user(username="finance_staff", password="StrongPassword123!", is_staff=True)
        self.client.force_authenticate(user=staff)
        res = self.client.get(serialized["receipt_image"])
        assert res.status_code == 200

    def test_payment_gateway_fails_closed_in_prod_without_keys(self, settings):
        settings.DEBUG = False
        settings.ALLOW_MOCK_INTEGRATIONS = False
        settings.MOYASAR_API_KEY = ""
        res = self.client.post("/api/v1/payments/checkout/", {
            "order_number": self.order.number,
            "phone": self.order.phone,
            "gateway": "moyasar",
        })
        assert res.status_code == 400
        assert "MOYASAR_API_KEY" in res.data["detail"]

    def test_payment_methods_filtered_by_country_ye(self):
        pm_cod = PaymentMethod.objects.create(
            name="الدفع عند الاستلام - تجريبي",
            type=PaymentMethod.Type.COD,
            allowed_countries=["SA", "YE"],
            is_active=True,
        )
        self.method_moyasar.blocked_countries = ["YE"]
        self.method_moyasar.save()

        res = self.client.get("/api/v1/payment-methods/?country=YE")
        assert res.status_code == 200
        items = res.data["results"] if "results" in res.data else res.data
        ids = [item["id"] for item in items]
        assert pm_cod.id in ids
        assert self.method_moyasar.id not in ids

