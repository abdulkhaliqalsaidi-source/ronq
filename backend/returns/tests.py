import pytest
from decimal import Decimal
from rest_framework.test import APIClient
from catalog.models import Category, Product
from delivery.models import Zone
from orders.models import Order
from orders.services import create_order
from payments.models import PaymentMethod
from returns.models import ReturnRequest
from returns.services import process_return_refund


@pytest.mark.django_db
class TestReturns:
    def setup_method(self):
        self.client = APIClient()
        self.cat = Category.objects.create(name="أجهزة", slug="devices")
        self.prod = Product.objects.create(
            name="شاشة ألعاب سامسونج أوديسي",
            slug="samsung-odyssey",
            category=self.cat,
            price=Decimal("1999.00"),
            stock_quantity=10,
        )
        self.zone = Zone.objects.create(name="الدمام", country_code="SA", delivery_fee=Decimal("30.00"), is_active=True)
        self.pm = PaymentMethod.objects.create(name="مدى", type=PaymentMethod.Type.MOYASAR, is_active=True)

        self.order = create_order(
            customer_name="ياسر الدوسري",
            phone="0504445566",
            country_code="SA",
            city="الدمام",
            region="الشرقية",
            postal_code="31411",
            zone_id=self.zone.id,
            address_text="حي الشاطئ",
            landmark="",
            payment_method_id=self.pm.id,
            items=[{"product_id": self.prod.id, "quantity": 1}],
        )

    def test_submit_return_request(self):
        order_item = self.order.items.first()
        res = self.client.post("/api/v1/returns/request/", {
            "order_number": self.order.number,
            "phone": "0504445566",
            "reason": ReturnRequest.Reason.DEFECTIVE,
            "customer_notes": "ظهور خطوط سوداء في الشاشة عند التشغيل",
            "items": [{"order_item_id": order_item.id, "quantity": 1}],
        }, format="json")

        assert res.status_code == 201
        assert res.data["number"].startswith("RMA-")
        assert res.data["status"] == "pending"

        # Unverified lookup blocked; matching phone succeeds
        assert self.client.get(f"/api/v1/returns/{res.data['number']}/").status_code == 404
        detail_res = self.client.get(f"/api/v1/returns/{res.data['number']}/?phone=0504445566")
        assert detail_res.status_code == 200

    def test_process_return_refund_and_credit_note(self):
        order_item = self.order.items.first()
        res = self.client.post("/api/v1/returns/request/", {
            "order_number": self.order.number,
            "phone": "0504445566",
            "reason": ReturnRequest.Reason.DEFECTIVE,
            "items": [{"order_item_id": order_item.id, "quantity": 1}],
        }, format="json")

        rma = ReturnRequest.objects.get(number=res.data["number"])
        credit_note = process_return_refund(return_request=rma, admin_notes="تم الفحص وثبوت العيب المصنعي")

        assert credit_note.credit_note_number.startswith("CN-")
        assert credit_note.amount == Decimal("1999.00")
        assert credit_note.vat_amount == Decimal("260.74")  # 1999 * 15 / 115
        assert len(credit_note.zatca_qr_base64) > 10

        rma.refresh_from_db()
        assert rma.status == ReturnRequest.Status.REFUNDED
