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
            "gateway": "moyasar",
            "return_url": "/checkout/success/",
        })
        assert res.status_code == 200
        assert "transaction_id" in res.data
        assert "redirect_url" in res.data

        tx = PaymentTransaction.objects.get(transaction_id=res.data["transaction_id"])
        assert tx.order == self.order
        assert tx.status == PaymentTransaction.Status.INITIATED

    def test_process_payment_webhook_confirms_order(self):
        # 1. Initiate
        init_res = self.client.post("/api/v1/payments/checkout/", {
            "order_number": self.order.number,
            "gateway": "moyasar",
        })
        tx_id = init_res.data["transaction_id"]

        # 2. Webhook callback
        webhook_res = self.client.post("/api/v1/payments/webhook/moyasar/", {
            "id": tx_id,
            "status": "paid",
            "amount": int(self.order.total * 100),
            "source": {"type": "mada"},
        }, format="json")
        assert webhook_res.status_code == 200
        assert webhook_res.data["status"] == "paid"

        # 3. Check order updated and auto-confirmed
        self.order.refresh_from_db()
        assert self.order.payment_status == "paid"
        assert self.order.status == OrderStatus.CONFIRMED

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

