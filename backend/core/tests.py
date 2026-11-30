import pytest
from decimal import Decimal
from rest_framework.test import APIClient
from core.models import (
    FAQItem,
    HeroBanner,
    PromoBanner,
    StaticPage,
    StoreSettings,
    TaxClass,
)


@pytest.mark.django_db
class TestCoreEndpoints:
    def setup_method(self):
        self.client = APIClient()

    def test_health_live(self):
        response = self.client.get("/api/v1/health/live/")
        assert response.status_code == 200
        assert response.data["status"] == "alive"

    def test_service_root_get_and_head(self):
        get_res = self.client.get("/")
        assert get_res.status_code == 200
        assert get_res.data["status"] == "ok"
        assert "api_v1" in get_res.data["endpoints"]

        head_res = self.client.head("/")
        assert head_res.status_code == 200
        assert not head_res.content

    def test_health_ready(self):
        response = self.client.get("/api/v1/health/ready/")
        assert response.status_code == 200
        assert response.data["status"] == "ready"
        assert response.data["checks"]["database"] is True

    def test_store_settings(self):
        settings = StoreSettings.get_solo()
        settings.store_name = "رَوْنَق"
        settings.currency = "SAR"
        settings.save()

        response = self.client.get("/api/v1/store-settings/")
        assert response.status_code == 200
        assert response.data["store_name"] == "رَوْنَق"
        assert response.data["currency"] == "SAR"

    def test_cms_hero_and_promo_banners(self):
        HeroBanner.objects.create(title="عروض الصيف الكبرى", sort_order=1, is_active=True)
        PromoBanner.objects.create(title="بنر فرعي", position=PromoBanner.Position.HOME_MIDDLE, is_active=True)

        res_hero = self.client.get("/api/v1/banners/hero/")
        assert res_hero.status_code == 200
        data_hero = res_hero.data.get("results", res_hero.data)
        assert len(data_hero) >= 1
        assert data_hero[0]["title"] == "عروض الصيف الكبرى"

        res_promo = self.client.get("/api/v1/banners/promo/?position=home_middle")
        assert res_promo.status_code == 200
        data_promo = res_promo.data.get("results", res_promo.data)
        assert len(data_promo) >= 1
        assert data_promo[0]["title"] == "بنر فرعي"

    def test_cms_static_pages_and_faqs(self):
        StaticPage.objects.create(title="سياسة الضمان", slug="warranty", content="شروط الضمان الذهبي", is_published=True)
        FAQItem.objects.create(category="شحن", question="كم يستغرق الشحن؟", answer="يومين عمل", is_active=True)

        res_page = self.client.get("/api/v1/pages/warranty/")
        assert res_page.status_code == 200
        assert res_page.data["title"] == "سياسة الضمان"

        res_faq = self.client.get("/api/v1/faqs/?category=شحن")
        assert res_faq.status_code == 200
        data_faq = res_faq.data.get("results", res_faq.data)
        assert len(data_faq) >= 1
        assert data_faq[0]["question"] == "كم يستغرق الشحن؟"

    def test_tax_classes_endpoint(self):
        TaxClass.objects.create(name="ضريبة 15%", code="VAT_15", rate=Decimal("15.00"), is_default=True)
        res = self.client.get("/api/v1/tax-classes/")
        assert res.status_code == 200
        data = res.data.get("results", res.data)
        assert len(data) >= 1
        assert data[0]["code"] == "VAT_15"

    def test_openapi_schema_endpoint(self):
        response = self.client.get("/api/schema/")
        assert response.status_code == 200

    def test_admin_audit_log_creation(self):
        from core.models import AdminAuditLog
        log = AdminAuditLog.objects.create(
            action="PRICE_CHANGE",
            resource_type="Product",
            resource_id="SKU-12345",
            details={"old_price": "4500.00", "new_price": "4299.00"},
            ip_address="127.0.0.1",
        )
        assert log.pk is not None
        assert "PRICE_CHANGE" in str(log)
        assert log.details["new_price"] == "4299.00"

    def test_bootstrap_deploy_command(self, monkeypatch):
        from django.contrib.auth import get_user_model
        from django.core.management import call_command
        from affiliate.models import AffiliateStore
        from seo.models import SeoSettings

        User = get_user_model()
        monkeypatch.setenv("DJANGO_SUPERUSER_USERNAME", "deploy_admin")
        monkeypatch.setenv("DJANGO_SUPERUSER_EMAIL", "deploy@rawnaq.sa")
        monkeypatch.setenv("DJANGO_SUPERUSER_PASSWORD", "StrongDeploy!2026")
        monkeypatch.setenv("PUBLIC_SITE_URL", "https://rawnaq-demo.onrender.com")
        monkeypatch.setenv("SEED_DEMO_ON_EMPTY", "True")

        call_command("bootstrap_deploy")

        assert User.objects.filter(username="deploy_admin", is_superuser=True).exists()
        assert SeoSettings.get_solo().public_base_url == "https://rawnaq-demo.onrender.com"
        assert AffiliateStore.objects.filter(slug="sephora-sa").exists()
        assert AffiliateStore.objects.filter(slug="golden-scent").exists()

    def test_bootstrap_deploy_purges_demo_and_adds_chicme(self, monkeypatch):
        from django.core.management import call_command
        from affiliate.models import AffiliateStore, ProductOffer
        from affiliate.services import safe_offer_destination
        from catalog.models import Brand, Category, Product
        from core.models import HeroBanner, PromoBanner

        call_command("seed_beauty_catalog")
        assert Product.objects.count() > 0
        assert ProductOffer.objects.count() > 0

        monkeypatch.setenv("SEED_DEMO_ON_EMPTY", "False")
        call_command("bootstrap_deploy")

        assert Product.objects.count() == 0
        assert ProductOffer.objects.count() == 0
        assert Brand.objects.count() == 0
        assert HeroBanner.objects.count() == 0
        assert PromoBanner.objects.count() == 0
        assert Category.objects.count() == 32
        assert AffiliateStore.objects.count() == 1

        chicme = AffiliateStore.objects.get(slug="chicme")
        assert chicme.network == AffiliateStore.Network.ADMITAD
        assert chicme.external_store_id == "gf807z8tarb47d024a04312b8f391a"
        assert "rzekl.com" in chicme.trusted_hosts()

        offer = ProductOffer(
            store=chicme,
            affiliate_url="https://rzekl.com/g/gf807z8tarb47d024a04312b8f391a/?ulp=https%3A%2F%2Fwww.chicme.com%2F",
        )
        assert safe_offer_destination(offer) == offer.affiliate_url

