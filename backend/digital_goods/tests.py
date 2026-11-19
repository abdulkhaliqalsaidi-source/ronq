import pytest
from decimal import Decimal
from rest_framework.test import APIClient
from catalog.models import Category, Product
from delivery.models import Zone
from digital_goods.models import DigitalCode, DigitalProductMetadata
from digital_goods.services import (
    allocate_digital_codes_for_order,
    import_batch_digital_codes,
)
from orders.services import create_order
from payments.models import PaymentMethod


@pytest.mark.django_db
class TestDigitalGoods:
    def setup_method(self):
        self.client = APIClient()
        self.cat = Category.objects.create(name="بطاقات إلكترونية", slug="digital-cards")
        self.prod = Product.objects.create(
            name="بطاقة بلايستيشن ستور 50 دولار - المتجر السعودي",
            slug="psn-50-sa",
            category=self.cat,
            price=Decimal("187.50"),
            stock_quantity=0,
            item_type=Product.ItemType.DIGITAL,
        )
        self.meta = DigitalProductMetadata.objects.create(
            product=self.prod,
            platform="PlayStation Network",
            region="المتجر السعودي (SA)",
            redemption_instructions="ادخل إلى متجر بلايستيشن، اختر استرداد الرموز (Redeem Code) ثم أدخل الرمز المكون من 12 خانة.",
        )
        self.zone = Zone.objects.create(name="رقمي", country_code="SA", delivery_fee=Decimal("0.00"), is_active=True)
        self.pm = PaymentMethod.objects.create(name="مدى", type=PaymentMethod.Type.MOYASAR, is_active=True)

        # Import 2 plain digital codes
        self.plain_keys = ["PSN-AAAA-BBBB-CCCC", "PSN-XXXX-YYYY-ZZZZ"]
        import_batch_digital_codes(product=self.prod, plain_codes=self.plain_keys, batch_number="B101")

    def test_codes_encrypted_at_rest_in_db(self):
        codes = DigitalCode.objects.filter(product=self.prod)
        assert codes.count() == 2
        for c in codes:
            # Must be encrypted ciphertext, NOT plaintext
            assert c.encrypted_code != self.plain_keys[0]
            assert c.encrypted_code != self.plain_keys[1]
            assert c.get_plain_code() in self.plain_keys

        self.prod.refresh_from_db()
        assert self.prod.stock_quantity == 2

    def test_order_and_reveal_digital_code(self):
        order = create_order(
            customer_name="عبدالرحمن",
            phone="0551234567",
            country_code="SA",
            city="الرياض",
            region="الرياض",
            postal_code="11421",
            zone_id=self.zone.id,
            address_text="تسليم فوري عبر الحساب",
            landmark="",
            payment_method_id=self.pm.id,
            items=[{"product_id": self.prod.id, "quantity": 1}],
        )

        order_item = order.items.first()

        # Before payment -> reveal should fail
        fail_res = self.client.post("/api/v1/digital-vault/reveal/", {
            "order_number": order.number,
            "item_id": order_item.id,
            "phone": "0551234567",
        })
        assert fail_res.status_code == 400
        assert "سداد" in fail_res.data["detail"]

        # Simulate order paid
        order.payment_status = "paid"
        order.save()
        allocate_digital_codes_for_order(order)

        # Wrong phone -> reject
        wrong_phone_res = self.client.post("/api/v1/digital-vault/reveal/", {
            "order_number": order.number,
            "item_id": order_item.id,
            "phone": "0559999999",
        })
        assert wrong_phone_res.status_code == 400

        # Correct phone -> reveal decrypted plain code
        success_res = self.client.post("/api/v1/digital-vault/reveal/", {
            "order_number": order.number,
            "item_id": order_item.id,
            "phone": "0551234567",
        })
        assert success_res.status_code == 200
        assert success_res.data["digital_code"] in self.plain_keys
        assert success_res.data["platform"] == "PlayStation Network"
        assert "استرداد الرموز" in success_res.data["instructions"]
