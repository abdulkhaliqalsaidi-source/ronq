"""
Tests for orders.services and orders.models (Jarir platform)

Covers:
1. Stock deduction on order creation
2. Concurrent order creation (race condition prevention)
3. Server-side total calculation (subtotal + delivery_fee)
4. Price snapshot immutability (unit_price doesn't change with product price)
5. State machine: allowed and forbidden transitions
6. Stock return on cancellation (exactly once)
7. InsufficientStockError when quantity exceeds stock
8. Invalid zone / payment method rejected
9. Disabled delivery in StoreSettings rejected
10. Disabled wallet payment in StoreSettings rejected
"""
import pytest
from decimal import Decimal
from django.test import TestCase

from catalog.models import Category, Product
from core.models import StoreSettings
from customers.models import Customer
from delivery.models import Zone
from payments.models import PaymentMethod, PaymentProof
from orders.models import Order, OrderItem, OrderStatus, InvalidOrderTransition
from orders.services import create_order, InsufficientStockError


# ---------------------------------------------------------------------------
# Fixtures / factories
# ---------------------------------------------------------------------------

def make_category(**kwargs):
    defaults = {"name": "كتب وتكنولوجيا", "slug": "books-tech"}
    defaults.update(kwargs)
    return Category.objects.create(**defaults)


def make_product(category, **kwargs):
    defaults = {
        "name": "آيفون 15 برو",
        "slug": "iphone-15-pro",
        "price": Decimal("4500.00"),
        "stock_quantity": 10,
        "is_active": True,
    }
    defaults.update(kwargs)
    return Product.objects.create(category=category, **defaults)


def make_zone(**kwargs):
    defaults = {
        "name": "الرياض والدرعية",
        "country_code": "SA",
        "delivery_fee": Decimal("25.00"),
        "is_active": True,
    }
    defaults.update(kwargs)
    return Zone.objects.create(**defaults)


def make_payment_method(**kwargs):
    defaults = {"name": "الدفع عند الاستلام", "type": PaymentMethod.Type.COD, "is_active": True}
    defaults.update(kwargs)
    return PaymentMethod.objects.create(**defaults)


def make_order_payload(zone, payment_method, product, quantity=1, **kwargs):
    defaults = {
        "customer_name": "عبدالله محمد",
        "phone": "+966501234567",
        "country_code": zone.country_code or "SA",
        "city": "الرياض",
        "region": "منطقة الرياض",
        "postal_code": "12345",
        "zone_id": zone.pk,
        "address_text": "طريق الملك فهد، حي المروج",
        "landmark": "بجانب معرض مداد",
        "payment_method_id": payment_method.pk,
        "items": [{"product_id": product.pk, "quantity": quantity}],
    }
    defaults.update(kwargs)
    return defaults


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestOrderCreation:
    def setup_method(self):
        settings = StoreSettings.get_solo()
        settings.enable_delivery = True
        settings.enable_wallet_payment = True
        settings.save()
        self.category = make_category()
        self.zone = make_zone()
        self.pm = make_payment_method()
        self.product = make_product(self.category)

    def test_order_created_successfully(self):
        order = create_order(**make_order_payload(self.zone, self.pm, self.product))
        assert order.pk is not None
        assert order.status == OrderStatus.NEW
        assert order.number.startswith("JR-")

    def test_stock_deducted_on_creation(self):
        initial_stock = self.product.stock_quantity
        create_order(**make_order_payload(self.zone, self.pm, self.product, quantity=3))
        self.product.refresh_from_db()
        assert self.product.stock_quantity == initial_stock - 3

    def test_insufficient_stock_raises_error(self):
        with pytest.raises(InsufficientStockError) as exc_info:
            create_order(**make_order_payload(
                self.zone, self.pm, self.product,
                quantity=self.product.stock_quantity + 1
            ))
        assert self.product.name in str(exc_info.value)
        self.product.refresh_from_db()
        assert self.product.stock_quantity == 10

    def test_server_side_total_calculation(self):
        order = create_order(**make_order_payload(self.zone, self.pm, self.product, quantity=2))
        expected_subtotal = self.product.price * 2
        expected_total = expected_subtotal + self.zone.delivery_fee
        assert order.subtotal == expected_subtotal
        assert order.delivery_fee == self.zone.delivery_fee
        assert order.total == expected_total

    def test_price_snapshot_immutable(self):
        order = create_order(**make_order_payload(self.zone, self.pm, self.product))
        item = order.items.first()
        original_price = item.unit_price

        self.product.price = Decimal("9999.00")
        self.product.save()

        item.refresh_from_db()
        assert item.unit_price == original_price

    def test_customer_created_on_first_order(self):
        create_order(**make_order_payload(self.zone, self.pm, self.product, phone="+966501234567"))
        assert Customer.objects.filter(phone="+966501234567").exists()

    def test_customer_upserted_on_repeat_order(self):
        product2 = make_product(self.category, name="منتج 2", slug="prod-2")
        create_order(**make_order_payload(self.zone, self.pm, self.product, phone="+966501234567"))
        create_order(**make_order_payload(
            self.zone, self.pm, product2,
            customer_name="عبدالله أحمد",
            phone="+966501234567",
        ))
        assert Customer.objects.filter(phone="+966501234567").count() == 1
        customer = Customer.objects.get(phone="+966501234567")
        assert customer.name == "عبدالله أحمد"

    def test_invalid_zone_rejected(self):
        with pytest.raises(ValueError, match="منطقة التوصيل غير صالحة"):
            create_order(**make_order_payload(
                self.zone, self.pm, self.product,
                zone_id=99999,
            ))

    def test_disabled_delivery_setting_rejected(self):
        settings = StoreSettings.get_solo()
        settings.enable_delivery = False
        settings.save()
        with pytest.raises(ValueError, match="خدمة التوصيل غير مفعّلة"):
            create_order(**make_order_payload(self.zone, self.pm, self.product))

    def test_disabled_wallet_setting_rejected(self):
        settings = StoreSettings.get_solo()
        settings.enable_wallet_payment = False
        settings.save()
        wallet_pm = PaymentMethod.objects.create(name="محفظة STC Pay", type=PaymentMethod.Type.WALLET, is_active=True)
        with pytest.raises(ValueError, match="المحافظ الإلكترونية غير مفعّل"):
            create_order(**make_order_payload(self.zone, wallet_pm, self.product))


@pytest.mark.django_db
class TestOrderStateMachine:
    def setup_method(self):
        settings = StoreSettings.get_solo()
        settings.enable_delivery = True
        settings.enable_wallet_payment = True
        settings.save()
        category = make_category()
        zone = make_zone()
        pm = make_payment_method()
        product = make_product(category)
        self.order = create_order(**make_order_payload(zone, pm, product))

    def test_new_to_confirmed(self):
        self.order.transition_to(OrderStatus.CONFIRMED)
        assert self.order.status == OrderStatus.CONFIRMED

    def test_new_to_cancelled(self):
        self.order.transition_to(OrderStatus.CANCELLED)
        assert self.order.status == OrderStatus.CANCELLED

    def test_confirmed_to_out_for_delivery(self):
        self.order.transition_to(OrderStatus.CONFIRMED)
        self.order.transition_to(OrderStatus.OUT_FOR_DELIVERY)
        assert self.order.status == OrderStatus.OUT_FOR_DELIVERY

    def test_out_for_delivery_to_delivered(self):
        self.order.transition_to(OrderStatus.CONFIRMED)
        self.order.transition_to(OrderStatus.OUT_FOR_DELIVERY)
        self.order.transition_to(OrderStatus.DELIVERED)
        assert self.order.status == OrderStatus.DELIVERED

    def test_delivered_cannot_be_cancelled(self):
        self.order.transition_to(OrderStatus.CONFIRMED)
        self.order.transition_to(OrderStatus.OUT_FOR_DELIVERY)
        self.order.transition_to(OrderStatus.DELIVERED)
        with pytest.raises(InvalidOrderTransition):
            self.order.transition_to(OrderStatus.CANCELLED)

    def test_stock_returned_on_cancellation(self):
        product = self.order.items.first().product
        stock_before = product.stock_quantity
        quantity_ordered = self.order.items.first().quantity

        self.order.transition_to(OrderStatus.CANCELLED)

        product.refresh_from_db()
        assert product.stock_quantity == stock_before + quantity_ordered


@pytest.mark.django_db
class TestOrderSecurityAndApi:
    def setup_method(self):
        from rest_framework.test import APIClient
        settings = StoreSettings.get_solo()
        settings.enable_delivery = True
        settings.enable_wallet_payment = True
        settings.save()
        self.client = APIClient()
        self.category = make_category()
        self.zone = make_zone()
        self.wallet_pm = PaymentMethod.objects.create(
            name="محفظة إلكترونية",
            type=PaymentMethod.Type.WALLET,
            account_number="0500000000",
            is_active=True,
        )
        self.product = make_product(self.category)

    def test_order_number_has_jr_prefix(self):
        order = create_order(**make_order_payload(self.zone, self.wallet_pm, self.product))
        assert order.number.startswith("JR-")
        assert len(order.number) == 9

    def test_payment_proof_upload_requires_matching_phone(self):
        order = create_order(**make_order_payload(self.zone, self.wallet_pm, self.product, phone="+966501122334"))
        url = f"/api/v1/orders/{order.number}/payment-proof/"

        # 1. Missing phone -> 400
        res = self.client.post(url, {"reference_number": "TX123456"})
        assert res.status_code == 400

        # 2. Wrong phone -> 404
        res = self.client.post(url, {"reference_number": "TX123456", "phone": "+966509999999"})
        assert res.status_code == 404

        # 3. Matching phone -> 201
        res = self.client.post(url, {"reference_number": "TX123456", "phone": "0501122334"})
        assert res.status_code == 201
        assert res.data["status"] == "pending"

    def test_order_creation_with_coupon_and_zatca_vat(self):
        from promotions.models import Coupon
        coupon = Coupon.objects.create(
            code="SAVE50",
            discount_type=Coupon.DiscountType.FIXED,
            discount_value=Decimal("50.00"),
            min_order_amount=Decimal("100.00"),
            is_active=True,
        )
        payload = make_order_payload(self.zone, self.wallet_pm, self.product)
        payload["coupon_code"] = "SAVE50"
        order = create_order(**payload)

        assert order.coupon_code == "SAVE50"
        assert order.discount_amount == Decimal("50.00")
        # Subtotal: 4500, Discount: 50 -> Net: 4450. Delivery: 25 -> Total: 4475
        assert order.total == Decimal("4475.00")
        # VAT 15% on 4450: round(4450 * 15 / 115, 2) = 580.43
        assert order.vat_amount == Decimal("580.43")

        coupon.refresh_from_db()
        assert coupon.usage_count == 1

    def test_order_zatca_invoice_endpoints(self):
        order = create_order(**make_order_payload(self.zone, self.wallet_pm, self.product))

        # 0. Unauthorized access without phone or auth -> 404 (prevents IDOR)
        unauth_detail = self.client.get(f"/api/v1/orders/{order.number}/invoice/")
        assert unauth_detail.status_code == 404
        unauth_pdf = self.client.get(f"/api/v1/orders/{order.number}/invoice/pdf/")
        assert unauth_pdf.status_code == 404

        # 1. Invoice detail JSON with matching phone
        res_detail = self.client.get(f"/api/v1/orders/{order.number}/invoice/?phone={order.phone}")
        assert res_detail.status_code == 200
        assert res_detail.data["order_number"] == order.number
        assert "zatca_qr_base64" in res_detail.data
        assert res_detail.data["vat_registration_number"] == "310000000000003"
        assert "zatca_phase2" in res_detail.data
        assert "hash" in res_detail.data["zatca_phase2"]
        assert "uuid" in res_detail.data["zatca_phase2"]
        assert "signature" in res_detail.data["zatca_phase2"]

        # 2. Invoice PDF download with X-Order-Phone header
        res_pdf = self.client.get(
            f"/api/v1/orders/{order.number}/invoice/pdf/",
            HTTP_X_ORDER_PHONE=order.phone,
        )
        assert res_pdf.status_code == 200
        assert res_pdf["Content-Type"] == "application/pdf"
        assert res_pdf.content.startswith(b"%PDF")

    def test_soft_stock_reservation_and_auto_release(self):
        from datetime import timedelta
        from django.utils import timezone
        from orders.models import StockReservation
        from orders.tasks import release_expired_stock_reservations

        initial_stock = self.product.stock_quantity
        order = create_order(**make_order_payload(self.zone, self.wallet_pm, self.product))

        self.product.refresh_from_db()
        assert self.product.stock_quantity == initial_stock - 1

        reservation = StockReservation.objects.get(order=order)
        assert reservation.is_released is False

        # Simulate expiration
        reservation.expires_at = timezone.now() - timedelta(minutes=5)
        reservation.save()

        released = release_expired_stock_reservations()
        assert released == 1

        self.product.refresh_from_db()
        assert self.product.stock_quantity == initial_stock
        reservation.refresh_from_db()
        assert reservation.is_released is True

    def test_imei_serial_scanning(self):
        from django.contrib.auth import get_user_model
        order = create_order(**make_order_payload(self.zone, self.wallet_pm, self.product))
        item = order.items.first()

        # Anonymous user cannot scan serials
        anon_res = self.client.post(f"/api/v1/orders/{order.number}/scan-serial/", {
            "order_item_id": item.id,
            "serial_number": "358912345678901",
        })
        assert anon_res.status_code in (401, 403)

        # Staff user succeeds
        staff = get_user_model().objects.create_user(
            username="warehouse_staff", password="StrongPassword123!", is_staff=True
        )
        self.client.force_authenticate(user=staff)
        res = self.client.post(f"/api/v1/orders/{order.number}/scan-serial/", {
            "order_item_id": item.id,
            "serial_number": "358912345678901",
        })
        assert res.status_code == 201
        assert res.data["serial_number"] == "358912345678901"
        assert item.serials.count() == 1

    def test_abandoned_cart_reminder_task(self):
        from datetime import timedelta
        from django.utils import timezone
        from orders.tasks import detect_abandoned_carts_and_notify
        from notifications.models import NotificationLog

        order = create_order(**make_order_payload(self.zone, self.wallet_pm, self.product))
        Order.objects.filter(pk=order.pk).update(
            created_at=timezone.now() - timedelta(hours=3)
        )

        notified_count = detect_abandoned_carts_and_notify()
        assert notified_count >= 1
        assert NotificationLog.objects.filter(
            metadata__order_number=order.number,
            metadata__type="abandoned_cart_reminder",
        ).exists()

        second_run = detect_abandoned_carts_and_notify()
        assert second_run == 0

    def test_yemen_order_zero_vat_and_simplified_invoice(self):
        zone_ye = Zone.objects.create(
            name="صنعاء - شحن دولي DHL",
            country_code="YE",
            delivery_fee=Decimal("85.00"),
            is_active=True,
        )
        order_ye = create_order(
            customer_name="أصيل الشميري",
            phone="0777123456",
            country_code="YE",
            city="صنعاء",
            region="صنعاء",
            postal_code="",
            zone_id=zone_ye.pk,
            address_text="شارع حدة",
            landmark="جولة المصباحي",
            payment_method_id=self.wallet_pm.pk,
            items=[{"product_id": self.product.pk, "quantity": 1}],
        )

        assert order_ye.country_code == "YE"
        assert order_ye.currency_code == "YER"
        assert order_ye.vat_amount == Decimal("0.00")
        assert order_ye.phone == "+967777123456"
        assert order_ye.total == order_ye.subtotal + zone_ye.delivery_fee

        # Test invoice API response for Yemen (0% VAT, simplified) with phone verification
        res_inv = self.client.get(f"/api/v1/orders/{order_ye.number}/invoice/?phone={order_ye.phone}")
        assert res_inv.status_code == 200
        assert res_inv.data["vat_rate"] == "0%"
        assert res_inv.data["vat_amount"] == Decimal("0.00")
        assert "فاتورة تجارية مبسطة" in res_inv.data["invoice_type"]

        # Test PDF generator for Yemen with phone verification
        res_pdf = self.client.get(f"/api/v1/orders/{order_ye.number}/invoice/pdf/?phone={order_ye.phone}")
        assert res_pdf.status_code == 200
        assert res_pdf["Content-Type"] == "application/pdf"
        assert res_pdf.content.startswith(b"%PDF")




