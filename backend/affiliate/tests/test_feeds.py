import tempfile
from decimal import Decimal

from django.core.files.base import ContentFile
from django.test import TestCase, override_settings

from affiliate.models import FeedSource, FeedSyncRun, ProductOffer
from affiliate.services import FeedImportError, sync_feed_source
from .factories import make_product, make_store


class AffiliateFeedImportTests(TestCase):
    def setUp(self):
        self.temporary_media = tempfile.TemporaryDirectory()
        override = override_settings(
            MEDIA_ROOT=self.temporary_media.name,
            PROTECTED_MEDIA_ROOT=self.temporary_media.name,
        )
        override.enable()
        self.addCleanup(override.disable)
        self.addCleanup(self.temporary_media.cleanup)
        self.product = make_product(slug="feed-match-product")
        self.store = make_store()
        self.source = FeedSource.objects.create(
            store=self.store, name="Partner export", format=FeedSource.Format.CSV,
            file="", enabled=True,
        )

    def upload_csv(self, contents):
        self.source.file.save("offers.csv", ContentFile(contents.encode("utf-8")), save=True)

    def test_dry_run_validates_without_creating_offers(self):
        self.upload_csv(
            "product_slug,price_sar,currency,affiliate_url,external_offer_id,in_stock\n"
            "feed-match-product,42.50,SAR,https://shop.example/item,partner-1,true\n"
        )
        result = sync_feed_source(self.source, dry_run=True)
        self.assertEqual(result["records_valid"], 1)
        self.assertEqual(result["records_rejected"], 0)
        self.assertFalse(ProductOffer.objects.exists())
        self.assertEqual(FeedSyncRun.objects.get(pk=result["run_id"]).status, FeedSyncRun.Status.DRY_RUN)

    def test_sync_upserts_and_only_touches_price_timestamp_when_price_changes(self):
        self.upload_csv(
            "product_slug,price_sar,currency,affiliate_url,external_offer_id,in_stock\n"
            "feed-match-product,42.50,SAR,https://shop.example/item,partner-1,true\n"
        )
        first = sync_feed_source(self.source)
        offer = ProductOffer.objects.get(external_offer_id="partner-1")
        original_price_timestamp = offer.price_updated_at
        self.assertEqual(first["offers_created"], 1)
        second = sync_feed_source(self.source)
        offer.refresh_from_db()
        self.assertEqual(second["offers_updated"], 1)
        self.assertEqual(offer.price_updated_at, original_price_timestamp)
        self.assertEqual(ProductOffer.objects.count(), 1)

        self.upload_csv(
            "product_slug,price_sar,currency,affiliate_url,external_offer_id,in_stock\n"
            "feed-match-product,40.00,SAR,https://shop.example/item,partner-1,true\n"
        )
        sync_feed_source(self.source)
        offer.refresh_from_db()
        self.assertEqual(offer.price_sar, Decimal("40.00"))
        self.assertGreater(offer.price_updated_at, original_price_timestamp)

    def test_non_sar_rows_are_rejected_not_converted(self):
        self.upload_csv(
            "product_slug,price_sar,currency,affiliate_url\n"
            "feed-match-product,10.00,AED,https://shop.example/item\n"
        )
        result = sync_feed_source(self.source)
        self.assertEqual(result["records_rejected"], 1)
        self.assertFalse(ProductOffer.objects.exists())

    def test_xml_with_dtd_is_rejected(self):
        self.source.format = FeedSource.Format.XML
        self.source.save(update_fields=["format"])
        self.source.file.save("offers.xml", ContentFile(b"<!DOCTYPE x [<!ENTITY y SYSTEM 'file:///etc/passwd'>]><x>&y;</x>"), save=True)
        with self.assertRaises(FeedImportError):
            sync_feed_source(self.source, dry_run=True)

    def test_semicolon_csv_and_formatted_sar_prices_import_cleanly(self):
        self.upload_csv(
            "id;product_slug;current_price;oldprice;currencyId;url;available\n"
            "offer-99;feed-match-product;1,149.50 SAR;1,399.00 SAR;SAR;https://shop.example/item-99;true\n"
        )
        result = sync_feed_source(self.source)
        self.assertEqual(result["records_valid"], 1)
        self.assertEqual(result["records_rejected"], 0)
        offer = ProductOffer.objects.get(external_offer_id="offer-99")
        self.assertEqual(offer.price_sar, Decimal("1149.50"))
        self.assertEqual(offer.original_price_sar, Decimal("1399.00"))
        self.assertTrue(offer.in_stock)

    def test_embedded_non_sar_price_reports_currency_error(self):
        self.upload_csv(
            "product_slug,price,affiliate_url\n"
            "feed-match-product,$29.99,https://shop.example/usd-item\n"
        )
        result = sync_feed_source(self.source, dry_run=True)
        self.assertEqual(result["records_rejected"], 1)
        run = FeedSyncRun.objects.get(pk=result["run_id"])
        self.assertIn("USD", run.error_summary)

    def test_admitad_nested_xml_offers_parse_correctly(self):
        self.source.format = FeedSource.Format.XML
        self.source.auto_create_products = True
        self.source.save(update_fields=["format", "auto_create_products"])
        xml_payload = (
            b'<?xml version="1.0" encoding="UTF-8"?>'
            b"<yml_catalog><shop><offers>"
            b'<offer id="cm-1" available="true">'
            b"<name>Summer Floral Dress</name>"
            b"<price>145.00 SAR</price>"
            b"<oldprice>190.00</oldprice>"
            b"<currencyId>SAR</currencyId>"
            b"<category>Women Fashion</category>"
            b"<vendor>ChicMe</vendor>"
            b"<images><image>https://shop.example/img.jpg</image></images>"
            b"<url>https://shop.example/dress-1</url>"
            b"</offer>"
            b"</offers></shop></yml_catalog>"
        )
        self.source.file.save("admitad.xml", ContentFile(xml_payload), save=True)
        result = sync_feed_source(self.source)
        self.assertEqual(result["records_valid"], 1)
        self.assertEqual(result["products_created"], 1)
        self.assertEqual(ProductOffer.objects.get(external_offer_id="cm-1").price_sar, Decimal("145.00"))

    def test_usd_feed_converts_only_when_convert_usd_to_sar_enabled(self):
        self.source.format = FeedSource.Format.CSV
        self.source.auto_create_products = True
        self.source.convert_usd_to_sar = False
        self.source.save(update_fields=["format", "auto_create_products", "convert_usd_to_sar"])
        self.upload_csv(
            "available;categoryId;currencyId;id;name;oldprice;picture;price;url;vendor\n"
            "true;Maxi Dresses;USD;1031;Floral Maxi Dress;;https://shop.example/a.jpg;20.00;https://shop.example/p/1;chicme\n"
        )
        rejected = sync_feed_source(self.source, dry_run=True)
        self.assertEqual(rejected["records_rejected"], 1)
        self.assertEqual(rejected["records_valid"], 0)

        self.source.convert_usd_to_sar = True
        self.source.save(update_fields=["convert_usd_to_sar"])
        accepted = sync_feed_source(self.source)
        self.assertEqual(accepted["records_valid"], 1)
        self.assertEqual(accepted["products_created"], 1)
        offer = ProductOffer.objects.get(external_offer_id="1031")
        self.assertEqual(offer.price_sar, Decimal("75.00"))
