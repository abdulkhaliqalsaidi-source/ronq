from decimal import Decimal
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from orders.models import Order, OrderItem, OrderStatus
from catalog.models import Product, Category
from returns.models import ReturnRequest, CreditNote
from delivery.models import Zone
from payments.models import PaymentMethod
from customers.models import Customer


User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def admin_user():
    return User.objects.create_superuser(
        username="admin_executive",
        email="admin@jarir.com",
        password="SuperPassword123!",
    )


@pytest.fixture
def regular_user():
    return User.objects.create_user(
        username="normal_shopper",
        email="shopper@jarir.com",
        password="UserPassword123!",
    )


@pytest.fixture
def sample_zone():
    return Zone.objects.create(name="الرياض والوسطى", country_code="SA", delivery_fee=Decimal("25.00"), is_active=True)


@pytest.fixture
def sample_pm():
    return PaymentMethod.objects.create(name="بطاقة مدى", type=PaymentMethod.Type.MOYASAR, is_active=True)


@pytest.fixture
def sample_customer():
    return Customer.objects.create(name="سعد العتيبي", phone="+966509998877")


@pytest.mark.django_db
class TestExecutiveAnalytics:
    def test_permission_denied_for_unauthenticated_or_regular_user(self, api_client, regular_user):
        # Unauthenticated
        resp = api_client.get("/api/v1/analytics/overview/")
        assert resp.status_code in (401, 403)

        # Regular non-staff user
        api_client.force_authenticate(user=regular_user)
        resp2 = api_client.get("/api/v1/analytics/overview/")
        assert resp2.status_code == 403

    def test_executive_overview_kpis_and_breakdowns(self, api_client, admin_user, sample_zone, sample_pm, sample_customer):
        cat = Category.objects.create(name="أجهزة ذكية", slug="smart-devices-analytics")
        prod = Product.objects.create(
            category=cat,
            name="آيفون 16 برو ماكس",
            slug="iphone-16-pro-max-analytics",
            sku="JR-IP16PM-ANA",
            price=Decimal("5000.00"),
            stock_quantity=25,
            is_active=True,
        )

        # Create orders
        o1 = Order.objects.create(
            customer=sample_customer,
            customer_name="سعد العتيبي",
            phone="+966509998877",
            city="الرياض",
            zone=sample_zone,
            payment_method=sample_pm,
            address_text="طريق الملك فهد، حي النخيل",
            subtotal=Decimal("5000.00"),
            delivery_fee=Decimal("0.00"),
            vat_amount=Decimal("652.17"),
            total=Decimal("5000.00"),
            fulfillment_type=Order.FulfillmentType.DELIVERY,
            status=OrderStatus.DELIVERED,
        )
        OrderItem.objects.create(
            order=o1,
            product=prod,
            product_name=prod.name,
            quantity=1,
            unit_price=prod.price,
        )

        cust2 = Customer.objects.create(name="خالد الغامدي", phone="+966508887766")
        o2 = Order.objects.create(
            customer=cust2,
            customer_name="خالد الغامدي",
            phone="+966508887766",
            city="جدة",
            zone=sample_zone,
            payment_method=sample_pm,
            address_text="شارع التحلية، حي الروضة",
            subtotal=Decimal("5000.00"),
            delivery_fee=Decimal("0.00"),
            vat_amount=Decimal("652.17"),
            total=Decimal("5000.00"),
            fulfillment_type=Order.FulfillmentType.PICKUP,
            status=OrderStatus.CONFIRMED,
        )
        OrderItem.objects.create(
            order=o2,
            product=prod,
            product_name=prod.name,
            quantity=1,
            unit_price=prod.price,
        )

        api_client.force_authenticate(user=admin_user)
        resp = api_client.get("/api/v1/analytics/overview/")
        assert resp.status_code == 200

        data = resp.json()
        assert "kpis" in data
        assert Decimal(data["kpis"]["gross_revenue"]) >= Decimal("10000.00")
        assert data["kpis"]["total_orders"] >= 2
        assert data["kpis"]["cancellation_rate_percentage"] == 0.0

        assert "fulfillment_breakdown" in data
        assert data["fulfillment_breakdown"]["home_delivery"]["orders_count"] >= 1
        assert data["fulfillment_breakdown"]["click_and_collect"]["orders_count"] >= 1

        assert len(data["top_selling_products"]) >= 1
        assert data["top_selling_products"][0]["product_name"] == prod.name

    def test_zatca_vat_tax_report(self, api_client, admin_user, sample_zone, sample_pm, sample_customer):
        cat = Category.objects.create(name="كتب عربية", slug="arabic-books-vat")
        prod = Product.objects.create(
            category=cat,
            name="كتاب النجاح",
            slug="book-success-vat",
            sku="JR-BOOK-VAT-01",
            price=Decimal("115.00"),
            stock_quantity=50,
            is_active=True,
        )

        order = Order.objects.create(
            customer=sample_customer,
            customer_name="ناصر الدوسري",
            phone="+966501114455",
            city="الدمام",
            zone=sample_zone,
            payment_method=sample_pm,
            address_text="شارع الكورنيش، حي الشاطئ",
            subtotal=Decimal("100.00"),
            vat_amount=Decimal("15.00"),
            delivery_fee=Decimal("0.00"),
            total=Decimal("115.00"),
            status=OrderStatus.DELIVERED,
        )

        # Credit note for return
        ret = ReturnRequest.objects.create(
            order=order,
            customer=sample_customer,
            reason=ReturnRequest.Reason.DEFECTIVE,
            status=ReturnRequest.Status.APPROVED,
        )
        CreditNote.objects.create(
            return_request=ret,
            credit_note_number="CN-TEST-001",
            amount=Decimal("115.00"),
            vat_amount=Decimal("15.00"),
        )

        api_client.force_authenticate(user=admin_user)
        resp = api_client.get("/api/v1/analytics/vat-report/")
        assert resp.status_code == 200

        data = resp.json()
        assert data["vat_standard_rate_percentage"] == 15.0
        assert "taxable_sales" in data
        assert "deductions_and_returns" in data
        assert "net_vat_payable_to_zatca" in data

    def test_low_stock_and_out_of_stock_inventory_report(self, api_client, admin_user):
        cat = Category.objects.create(name="إكسسوارات", slug="accessories-stock-alert")
        Product.objects.create(
            category=cat,
            name="شاحن سريع 65 واط",
            slug="fast-charger-65w-alert",
            sku="JR-CHG-65W",
            price=Decimal("99.00"),
            stock_quantity=3,  # <= 10 -> Low stock
            is_active=True,
        )
        Product.objects.create(
            category=cat,
            name="سماعة سلكية كلاسيك",
            slug="wired-earphones-classic-alert",
            sku="JR-EAR-CLAS",
            price=Decimal("29.00"),
            stock_quantity=0,  # 0 -> Out of stock
            is_active=True,
        )

        api_client.force_authenticate(user=admin_user)
        resp = api_client.get("/api/v1/analytics/low-stock/?threshold=5")
        assert resp.status_code == 200

        data = resp.json()
        assert data["threshold"] == 5
        assert data["low_stock_count"] >= 1
        assert data["out_of_stock_count"] >= 1
        low_names = [i["name"] for i in data["low_stock_items"]]
        out_names = [i["name"] for i in data["out_of_stock_items"]]
        assert "شاحن سريع 65 واط" in low_names
        assert "سماعة سلكية كلاسيك" in out_names
