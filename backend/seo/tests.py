from __future__ import annotations

from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from affiliate.tests.factories import make_offer, make_product, make_store
from catalog.models import Category
from core.models import AdminAuditLog, StoreSettings
from seo.cwv_service import classify_cwv_status, get_cwv_dashboard_summary
from seo.gsc_service import get_gsc_connection_status
from seo.models import (
    BlogArticle,
    CoreWebVitalsRecord,
    SeoAlert,
    SeoNotification,
    SeoOverviewSnapshot,
    SeoRecommendation,
    SeoScanRun,
    SeoSettings,
)
from seo.recommendations import (
    apply_recommendation,
    generate_seo_recommendations,
    preview_recommendation,
    reject_recommendation,
)
from seo.services import enqueue_seo_audit, mark_notifications_read, update_alert_status
from seo.structured_data_validator import validate_html_structured_data

User = get_user_model()


class SeoManagementSystemTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.admin = User.objects.create_superuser(
            username="seo_admin",
            email="seo@rawnaq.local",
            password="StrongPass!2026",
        )
        self.category = Category.objects.create(
            name="العناية بالبشرة",
            name_en="Skincare",
            slug="skincare",
            description="مستحضرات العناية الأصلية ومقارنة العروض",
            seo_title="العناية بالبشرة | رَوْنَق",
            seo_description="قارني عروض منتجات العناية بالبشرة عبر المتاجر الشريكة",
            is_active=True,
        )
        self.product = make_product(name="سيروم فيتامين سي", slug="vitamin-c-serum", price="149.00")
        self.product.category = self.category
        self.product.seo_title = "سيروم فيتامين سي | رَوْنَق"
        self.product.seo_description = "مقارنة أسعار سيروم فيتامين سي عبر المتاجر المعتمدة"
        self.product.primary_image_alt = "سيروم فيتامين سي"
        self.product.description = "سيروم عناية مركز يساعد على نضارة البشرة ومقارنة الأسعار عبر الشركاء."
        self.product.save()

        self.store = make_store(name="Sephora SA", slug="sephora-sa")
        self.offer = make_offer(product=self.product, store=self.store, price="135.00")

        self.article = BlogArticle.objects.create(
            title="دليل اختيار سيروم البشرة المناسب",
            title_en="Skincare Serum Buying Guide",
            slug="serum-guide",
            content="محتوى تحريري تفصيلي لمساعدة المتسوقة على مقارنة التركيبات الآمنة قبل الشراء.",
            excerpt="مقارنة عملية لأشهر تركيبات سيروم البشرة.",
            is_published=True,
            seo_title="دليل اختيار سيروم البشرة | رَوْنَق",
            seo_description="دليل عملي لاختيار سيروم البشرة ومقارنة الأسعار.",
            featured_image_alt="دليل سيروم البشرة",
        )

    def test_public_sitemaps_robots_and_meta_endpoints(self):
        cfg = SeoSettings.get_solo()
        cfg.public_base_url = "https://rawnaq.sa"
        cfg.save()

        robots_res = self.client.get("/robots.txt")
        self.assertEqual(robots_res.status_code, 200)
        robots_text = robots_res.content.decode("utf-8")
        self.assertIn("Sitemap:", robots_text)
        self.assertIn("/sitemap.xml", robots_text)

        sitemap_res = self.client.get("/sitemap.xml")
        self.assertEqual(sitemap_res.status_code, 200)
        self.assertIn("/sitemaps/products.xml", sitemap_res.content.decode("utf-8"))

        prod_map = self.client.get("/sitemaps/products.xml")
        self.assertEqual(prod_map.status_code, 200)
        self.assertIn(f"/product/{self.product.slug}", prod_map.content.decode("utf-8"))

        meta_res = self.client.get("/api/v1/seo/meta/", {"path": f"/product/{self.product.slug}"})
        self.assertEqual(meta_res.status_code, 200)
        self.assertTrue(meta_res.data["found"])
        self.assertEqual(meta_res.data["canonical"], f"https://rawnaq.sa/product/{self.product.slug}")
        self.assertIn("schemas", meta_res.data)

    def test_structured_data_validator_detects_invalid_and_merchant_warnings(self):
        valid_html = (
            '<script type="application/ld+json">'
            '{"@context":"https://schema.org","@type":"Product","name":"سيروم","image":["/a.jpg"],'
            '"description":"وصف","offers":{"@type":"AggregateOffer","priceCurrency":"SAR","lowPrice":"135.00","highPrice":"149.00","offerCount":1}}'
            "</script>"
        )
        ok_report = validate_html_structured_data(valid_html)
        self.assertTrue(ok_report["valid"])
        self.assertEqual(len(ok_report["errors"]), 0)

        bad_html = (
            '<script type="application/ld+json">'
            '{"@context":"https://schema.org","@type":"Product","name":"سيروم",'
            '"offers":{"@type":"Offer","priceCurrency":"SAR","price":"0","shippingDetails":{"@type":"OfferShippingDetails"}}}'
            "</script>"
        )
        bad_report = validate_html_structured_data(bad_html)
        self.assertFalse(bad_report["valid"])
        self.assertGreater(len(bad_report["errors"]), 0)
        self.assertGreater(len(bad_report["warnings"]), 0)

    def test_audit_engine_detects_csr_shell_and_enforces_verify_before_resolve(self):
        cfg = SeoSettings.get_solo()
        cfg.public_base_url = "https://rawnaq.sa"
        cfg.save()

        # Simulate Nuxt SPA / empty CSR shell returned for single URL audit
        csr_html = '<!doctype html><html><head><title>App</title></head><body><div id="__nuxt"></div></body></html>'
        with patch("seo.audit_engine._fetch_live_http") as mocked_fetch:
            mocked_fetch.return_value = {
                "ok": True,
                "status_code": 200,
                "headers": {},
                "html": csr_html,
                "html_bytes": len(csr_html),
                "response_time_ms": 42,
                "redirect_chain": [],
                "final_url": f"https://rawnaq.sa/product/{self.product.slug}",
                "error": "",
            }
            res = enqueue_seo_audit(
                trigger_type=SeoScanRun.TriggerType.SINGLE_URL,
                target_scope="single_url",
                target_url=f"/product/{self.product.slug}",
                scan_key="test-csr-empty",
                actor=self.admin,
                immediate=True,
                respect_rate_limit=False,
                crawl_mode="live_http",
            )

        self.assertEqual(res["scan_run"].status, SeoScanRun.Status.COMPLETED)
        csr_alert = SeoAlert.objects.filter(
            rule_code="ssr_empty_initial_html",
            affected_url=f"/product/{self.product.slug}",
        ).first()
        self.assertIsNotNone(csr_alert)
        self.assertEqual(csr_alert.severity, SeoAlert.Severity.CRITICAL)

        # Manual attempt to mark resolved MUST fail
        self.client.force_authenticate(user=self.admin)
        patch_res = self.client.patch(
            f"/api/v1/admin/seo/alerts/{csr_alert.pk}/status/",
            {"status": "resolved"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, 400)

        # Verify-resolve when SSR HTML is now healthy resolves the alert genuinely
        healthy_ssr_html = (
            '<!doctype html><html lang="ar" dir="rtl"><head>'
            f'<title>{self.product.seo_title}</title>'
            f'<meta name="description" content="{self.product.seo_description}" />'
            f'<link rel="canonical" href="https://rawnaq.sa/product/{self.product.slug}" />'
            '<meta name="viewport" content="width=device-width, initial-scale=1" />'
            '<meta name="robots" content="index, follow" />'
            '<script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"سيروم فيتامين سي","description":"وصف دقيق"}</script>'
            '</head><body><div id="__nuxt"><nav aria-label="breadcrumb"><a href="/">الرئيسية</a></nav>'
            f'<h1>{self.product.name}</h1><p>قد يحتوي هذا الموقع على روابط تسويق بالعمولة. '
            + ("وصف عناية بالبشرة ومقارنة عروض الشركاء. " * 25)
            + f'</p><a href="/go/{self.offer.pk}" rel="nofollow sponsored noopener">زيارة</a>'
            '<img src="/media/test.jpg" alt="سيروم فيتامين سي" /></div></body></html>'
        )
        with patch("seo.audit_engine._fetch_live_http") as mocked_fetch:
            mocked_fetch.return_value = {
                "ok": True,
                "status_code": 200,
                "headers": {},
                "html": healthy_ssr_html,
                "html_bytes": len(healthy_ssr_html),
                "response_time_ms": 28,
                "redirect_chain": [],
                "final_url": f"https://rawnaq.sa/product/{self.product.slug}",
                "error": "",
            }
            verify_res = self.client.post(f"/api/v1/admin/seo/alerts/{csr_alert.pk}/verify-resolve/")

        self.assertEqual(verify_res.status_code, 200)
        self.assertTrue(verify_res.data["resolved"])
        csr_alert.refresh_from_db()
        self.assertEqual(csr_alert.status, SeoAlert.Status.RESOLVED)

    def test_audit_rate_limiting_and_deduplication(self):
        cfg = SeoSettings.get_solo()
        cfg.audit_rate_limit_seconds = 120
        cfg.save()

        with patch("seo.services.execute_seo_audit"):
            first = enqueue_seo_audit(
                trigger_type=SeoScanRun.TriggerType.MANUAL,
                target_scope="full_site",
                scan_key="dedup-test-key",
                actor=self.admin,
                immediate=True,
                respect_rate_limit=True,
            )
            self.assertFalse(first.get("rate_limited"))

            dedup_hit = enqueue_seo_audit(
                trigger_type=SeoScanRun.TriggerType.MANUAL,
                target_scope="full_site",
                scan_key="dedup-test-key",
                actor=self.admin,
                immediate=True,
                respect_rate_limit=True,
            )
            self.assertTrue(dedup_hit.get("deduplicated"))

            first["scan_run"].status = SeoScanRun.Status.COMPLETED
            first["scan_run"].save(update_fields=["status"])

            second = enqueue_seo_audit(
                trigger_type=SeoScanRun.TriggerType.MANUAL,
                target_scope="full_site",
                scan_key="dedup-test-key",
                actor=self.admin,
                immediate=True,
                respect_rate_limit=True,
            )
            self.assertTrue(second.get("rate_limited"))

    def test_recommendations_preview_edit_apply_and_reject(self):
        missing_prod = make_product(name="كريم مرطب", slug="hydrating-cream", price="89.00")
        missing_prod.category = self.category
        missing_prod.save()

        count = generate_seo_recommendations()
        self.assertGreater(count, 0)

        rec = SeoRecommendation.objects.filter(
            target_type="product",
            target_id=str(missing_prod.pk),
            recommendation_type="meta_description",
        ).first()
        self.assertIsNotNone(rec)

        preview = preview_recommendation(rec)
        self.assertTrue(preview["auto_applicable"])

        apply_recommendation(
            rec=rec,
            actor=self.admin,
            edited_changes={"field": "seo_description", "proposed": "وصف معتمد لكريم مرطب من قسم العناية بالبشرة"},
        )
        missing_prod.refresh_from_db()
        self.assertEqual(missing_prod.seo_description, "وصف معتمد لكريم مرطب من قسم العناية بالبشرة")
        self.assertTrue(AdminAuditLog.objects.filter(action="apply_seo_recommendation").exists())

        title_rec = SeoRecommendation.objects.filter(
            target_type="product",
            target_id=str(missing_prod.pk),
            recommendation_type="meta_title",
        ).first()
        if title_rec:
            reject_recommendation(rec=title_rec, actor=self.admin, reason="تمت كتابته يدوياً")
            title_rec.refresh_from_db()
            self.assertEqual(title_rec.status, SeoRecommendation.Status.REJECTED)

    def test_gsc_unconfigured_and_cwv_lab_vs_field_separation(self):
        status = get_gsc_connection_status()
        self.assertFalse(status["configured"])
        self.assertTrue(status["requires_manual_configuration"])

        self.assertEqual(classify_cwv_status(lcp_ms=2100, inp_ms=150, cls=0.05), CoreWebVitalsRecord.VitalStatus.GOOD)
        self.assertEqual(classify_cwv_status(lcp_ms=4200, inp_ms=150, cls=0.05), CoreWebVitalsRecord.VitalStatus.POOR)

        CoreWebVitalsRecord.objects.create(
            url="https://rawnaq.sa/",
            page_type="home",
            strategy="mobile",
            data_source=CoreWebVitalsRecord.DataSource.PSI_LAB,
            lcp_ms=1950,
            inp_ms=120,
            cls=0.04,
            status=CoreWebVitalsRecord.VitalStatus.GOOD,
        )
        cwv = get_cwv_dashboard_summary()
        self.assertEqual(len(cwv["lab_records"]), 1)
        self.assertEqual(len(cwv["field_records"]), 0)

    def test_notifications_mark_read_and_admin_rbac_with_secret_masking(self):
        # Unauthenticated rejected
        unauth = self.client.get("/api/v1/admin/seo/overview/")
        self.assertEqual(unauth.status_code, 401)

        # Authenticated overview returns 17 real KPIs
        self.client.force_authenticate(user=self.admin)
        ov = self.client.get("/api/v1/admin/seo/overview/")
        self.assertEqual(ov.status_code, 200)
        for key in ("indexable_pages", "products", "categories", "articles"):
            self.assertIn(key, ov.data["counts"])
        for key in ("missing_seo_title", "missing_meta_description", "canonical_issues", "duplicate_content", "structured_data_errors", "broken_links", "missing_h1", "images_missing_alt", "thin_content"):
            self.assertIn(key, ov.data["issues"])
        for key in ("sitemap", "robots", "gsc", "cwv"):
            self.assertIn(key, ov.data["integrations"])

        # Notification read workflow
        notif = SeoNotification.objects.create(
            title="تنبيه تجريبي",
            message="تفاصيل",
            notification_type=SeoNotification.NotificationType.ALERT_NEW,
            severity="high",
        )
        mark_notifications_read(notification_id=notif.pk)
        notif.refresh_from_db()
        self.assertTrue(notif.is_read)

        # Secrets masked in settings response
        cfg = SeoSettings.get_solo()
        cfg.telegram_bot_token = "123456:SECRET_TOKEN_XYZ"
        cfg.save()
        settings_res = self.client.get("/api/v1/admin/seo/settings/")
        self.assertEqual(settings_res.status_code, 200)
        self.assertTrue(settings_res.data["has_telegram_token"])
        self.assertNotIn("SECRET_TOKEN_XYZ", str(settings_res.data.get("telegram_bot_token", "")))

    def test_api_roots_expose_dashboard_and_seo_routes(self):
        v1_root = self.client.get("/api/v1/")
        self.assertEqual(v1_root.status_code, 200)
        self.assertIn("admin", v1_root.data)
        self.assertIn("products", v1_root.data)
        self.assertIn("seo-meta", v1_root.data)

        admin_root = self.client.get("/api/v1/admin/")
        self.assertEqual(admin_root.status_code, 200)
        for key in ("auth-login", "auth-me", "overview", "audit-logs", "settings", "affiliate", "seo", "seo-overview", "products"):
            self.assertIn(key, admin_root.data)

        seo_root = self.client.get("/api/v1/admin/seo/")
        self.assertEqual(seo_root.status_code, 200)
        for key in ("overview", "settings", "audit-run", "alerts", "recommendations", "products", "categories", "articles", "sitemaps", "cwv"):
            self.assertIn(key, seo_root.data)

        aff_root = self.client.get("/api/v1/admin/affiliate/")
        self.assertEqual(aff_root.status_code, 200)
        for key in ("stores", "offers", "analytics", "quick-product"):
            self.assertIn(key, aff_root.data)

    def test_offline_celery_broker_falls_back_without_blocking(self):
        with patch("core.celery_utils.is_celery_broker_available", return_value=False):
            with patch("seo.tasks.run_seo_audit_task.delay") as mocked_delay:
                res = enqueue_seo_audit(
                    trigger_type=SeoScanRun.TriggerType.PRODUCT_UPDATED,
                    target_scope="single_url",
                    target_url=f"/product/{self.product.slug}",
                    scan_key=f"product:{self.product.pk}:offline",
                    actor=self.admin,
                    immediate=False,
                    respect_rate_limit=False,
                )
        mocked_delay.assert_not_called()
        self.assertFalse(res["queued"])
        self.assertEqual(res["scan_run"].status, SeoScanRun.Status.COMPLETED)
