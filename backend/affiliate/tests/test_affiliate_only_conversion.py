from __future__ import annotations

import io
import json
import socket
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient

from affiliate.models import AffiliateStore, ClickLog, FeedSource, ProductOffer
from affiliate.services import FeedImportError, sync_feed_source, validate_remote_feed_url
from catalog.models import Brand, Category, Product

User = get_user_model()


def _make_staff(username: str, perms: list[tuple[str, str]] | None = None, *, is_superuser: bool = False):
    user = User.objects.create_user(
        username=username,
        email=f"{username}@rawnaq.test",
        password="test-password-123",
        is_staff=True,
        is_superuser=is_superuser,
    )
    if perms:
        perm_objs = [
            Permission.objects.get(content_type__app_label=app_label, codename=codename)
            for app_label, codename in perms
        ]
        user.user_permissions.add(*perm_objs)
    return user


def _make_store(slug: str = "golden-scent") -> AffiliateStore:
    return AffiliateStore.objects.create(
        name="قولدن سنت",
        slug=slug,
        merchant_key=f"mk-{slug}",
        network=AffiliateStore.Network.DIRECT,
        website_url="https://www.goldenscent.com",
        allowed_domains=["www.goldenscent.com"],
        is_active=True,
    )


class _FakeHttpResponse:
    def __init__(self, payload: bytes):
        self._buf = io.BytesIO(payload)

    def read(self, n: int = -1) -> bytes:
        return self._buf.read(n)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return False


@pytest.mark.django_db
def test_csv_feed_auto_creates_products_categories_brands_and_offers():
    store = _make_store()
    csv_body = (
        "name,name_en,category,brand,price_sar,original_price_sar,currency,affiliate_url,coupon_code,image_url,in_stock\n"
        "عطر ورد الطائف الفاخر,Taif Rose Eau de Parfum,نيش ورد,دار الطائف,349.00,420.00,SAR,"
        "https://www.goldenscent.com/p/taif-rose,ROSE10,/assets/beauty/products/perfume.svg,true\n"
    ).encode("utf-8")

    source = FeedSource.objects.create(
        store=store,
        name="تغذية قولدن سنت",
        format=FeedSource.Format.CSV,
        file=SimpleUploadedFile("beauty.csv", csv_body, content_type="text/csv"),
        auto_create_products=True,
        enabled=True,
    )

    dry = sync_feed_source(source, dry_run=True)
    assert dry["records_read"] == 1
    assert dry["records_valid"] == 1
    assert dry["products_created"] == 0
    assert Product.objects.count() == 0
    assert ProductOffer.objects.count() == 0

    live = sync_feed_source(source, dry_run=False)
    assert live["products_created"] == 1
    assert live["offers_created"] == 1
    assert live["records_rejected"] == 0

    product = Product.objects.get(name="عطر ورد الطائف الفاخر")
    assert product.attributes.get("_primary_image") == "/assets/beauty/products/perfume.svg"
    assert Category.objects.filter(name="نيش ورد", is_active=True).exists()
    assert Brand.objects.filter(name="دار الطائف", is_active=True).exists()
    offer = ProductOffer.objects.get(product=product, store=store)
    assert offer.price_sar == Decimal("349.00")
    assert offer.coupon_code == "ROSE10"

    # Re-syncing the same CSV updates the offer cleanly instead of duplicating product/offer.
    second = sync_feed_source(source, dry_run=False)
    assert second["products_created"] == 0
    assert second["offers_updated"] == 1
    assert Product.objects.count() == 1
    assert ProductOffer.objects.count() == 1


@pytest.mark.django_db
def test_json_remote_feed_sync_and_ssrf_blocking():
    store = _make_store("sephora-test")
    store.website_url = "https://www.sephora.com"
    store.allowed_domains = ["www.sephora.com"]
    store.save()

    user = _make_staff("feed_manager", [("affiliate", "manage_feeds"), ("affiliate", "view_productoffer")])
    client = APIClient()
    client.force_authenticate(user=user)

    source = FeedSource.objects.create(
        store=store,
        name="سيفورا JSON",
        format=FeedSource.Format.JSON,
        source_url="https://feeds.sephora.com/sa-beauty.json",
        auto_create_products=True,
        enabled=True,
    )

    remote_json = json.dumps(
        {
            "products": [
                {
                    "title": "ماسكارا سيفورا المكثفة",
                    "title_en": "Sephora Lash Mascara",
                    "category": "مكياج العيون",
                    "brand": "Sephora Collection",
                    "price": "89.00",
                    "url": "https://www.sephora.com/sa/en/p/lash-mascara",
                    "image": "https://www.sephora.com/assets/mascara.jpg",
                    "currency": "SAR",
                    "in_stock": True,
                }
            ]
        },
        ensure_ascii=False,
    ).encode("utf-8")

    public_addr = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]
    with patch("affiliate.services.socket.getaddrinfo", return_value=public_addr), patch(
        "affiliate.services.urllib.request.OpenerDirector.open", return_value=_FakeHttpResponse(remote_json)
    ):
        resp = client.post(
            f"/api/v1/admin/affiliate/feeds/{source.pk}/sync/",
            {"dry_run": False, "immediate": True},
            format="json",
        )

    assert resp.status_code == 200
    assert resp.data["products_created"] == 1
    assert resp.data["offers_created"] == 1
    assert Product.objects.filter(name="ماسكارا سيفورا المكثفة").exists()

    # SSRF validation checks
    for blocked in (
        "http://feeds.sephora.com/feed.json",
        "https://127.0.0.1/feed.csv",
        "https://169.254.169.254/latest/meta-data/",
        "https://user:pass@feeds.sephora.com/feed.csv",
    ):
        with pytest.raises(DjangoValidationError):
            validate_remote_feed_url(blocked, resolve_dns=False)

    private_addr = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.5", 443))]
    with patch("affiliate.services.socket.getaddrinfo", return_value=private_addr):
        with pytest.raises(FeedImportError):
            validate_remote_feed_url("https://internal.partner.example/feed.csv", resolve_dns=True)


@pytest.mark.django_db
def test_quick_affiliate_product_endpoint_and_permissions():
    store = _make_store()
    cat = Category.objects.create(name="العناية بالوجه", slug="face-care", is_active=True)

    unprivileged = _make_staff("viewer_only")
    client = APIClient()
    client.force_authenticate(user=unprivileged)
    denied = client.post("/api/v1/admin/affiliate/quick-product/", {}, format="json")
    assert denied.status_code == 403

    staff = _make_staff(
        "merchandiser",
        [("catalog", "add_product"), ("affiliate", "add_productoffer")],
    )
    client.force_authenticate(user=staff)

    ok_resp = client.post(
        "/api/v1/admin/affiliate/quick-product/",
        {
            "name": "سيروم هيالورونيك أسيد",
            "name_en": "Hyaluronic Acid Serum",
            "category": cat.pk,
            "store": store.pk,
            "affiliate_url": "https://www.goldenscent.com/p/hyaluronic-serum",
            "price_sar": "115.00",
            "original_price_sar": "140.00",
            "coupon_code": "GLOW15",
            "image_url": "/assets/beauty/products/serum.svg",
        },
        format="json",
    )
    assert ok_resp.status_code == 201
    product = Product.objects.get(pk=ok_resp.data["product_id"])
    assert product.attributes.get("_primary_image") == "/assets/beauty/products/serum.svg"
    assert ProductOffer.objects.filter(product=product, store=store, is_active=True).exists()

    # Untrusted affiliate URL rejects without creating orphaned product.
    count_before = Product.objects.count()
    bad_resp = client.post(
        "/api/v1/admin/affiliate/quick-product/",
        {
            "name": "منتج رابط مرفوض",
            "category": cat.pk,
            "store": store.pk,
            "affiliate_url": "https://untrusted-site.example/item",
            "price_sar": "50.00",
        },
        format="json",
    )
    assert bad_resp.status_code == 400
    assert Product.objects.count() == count_before


@pytest.mark.django_db
def test_feed_template_downloads():
    user = _make_staff("template_user", [("affiliate", "manage_feeds")])
    client = APIClient()
    client.force_authenticate(user=user)

    for fmt, expected_marker in (("csv", "name"), ("xml", "<products>"), ("json", '"products"')):
        resp = client.get(f"/api/v1/admin/affiliate/feed-template/?template={fmt}")
        assert resp.status_code == 200
        text = resp.content.decode("utf-8-sig")
        assert expected_marker in text

    bad = client.get("/api/v1/admin/affiliate/feed-template/?template=xlsx")
    assert bad.status_code == 400


@pytest.mark.django_db
def test_legacy_orders_routes_removed_and_affiliate_overview_stats():
    store = _make_store()
    cat = Category.objects.create(name="العطور", slug="perfumes", is_active=True)
    product = Product.objects.create(
        name="عطر اختبار",
        slug="test-perfume",
        category=cat,
        price=Decimal("199.00"),
        attributes={"_primary_image": "/assets/beauty/products/perfume.svg"},
        stock_quantity=50,
        is_active=True,
    )
    offer = ProductOffer.objects.create(
        product=product,
        store=store,
        affiliate_url="https://www.goldenscent.com/p/test-perfume",
        price_sar=Decimal("199.00"),
        is_active=True,
    )
    ClickLog.objects.create(offer=offer, referrer="https://rawnaq.sa")

    superuser = _make_staff("admin_root", is_superuser=True)
    client = APIClient()
    client.force_authenticate(user=superuser)

    assert client.get("/api/v1/admin/orders/").status_code == 404
    assert client.get("/api/v1/admin/payment-proofs/").status_code == 404
    assert client.get("/api/v1/payments/methods/").status_code == 404

    overview = client.get("/api/v1/admin/overview/")
    assert overview.status_code == 200
    assert overview.data["products"]["with_offers"] == 1
    assert overview.data["affiliate"]["stores_active"] == 1
    assert overview.data["affiliate"]["offers_active"] == 1
    assert overview.data["affiliate"]["total_clicks"] == 1
    assert "low_stock" not in overview.data["products"]
    assert "customers" not in overview.data

    products_res = client.get("/api/v1/admin/products/")
    assert products_res.status_code == 200
    items = products_res.data.get("results", products_res.data)
    assert len(items) == 1
    assert items[0]["primary_image"].endswith("/assets/beauty/products/perfume.svg")
    assert items[0]["affiliate_summary"]["offer_count"] == 1
    assert items[0]["affiliate_summary"]["best_price_sar"] == "199.00"


@pytest.mark.django_db
def test_public_product_list_includes_best_original_price_without_altering_summary():
    store = _make_store("goldenscent-orig")
    cat = Category.objects.create(name="العناية", slug="skincare-orig", is_active=True)
    product = Product.objects.create(
        name="سيروم فيتامين سي",
        slug="vitc-orig",
        category=cat,
        price=Decimal("200.00"),
        is_active=True,
    )
    ProductOffer.objects.create(
        product=product,
        store=store,
        affiliate_url="https://www.goldenscent.com/p/vitc-orig",
        price_sar=Decimal("180.00"),
        original_price_sar=Decimal("240.00"),
        in_stock=True,
        is_active=True,
        last_synced_at=timezone.now(),
    )

    client = APIClient()
    res = client.get("/api/v1/products/")
    assert res.status_code == 200
    items = res.data.get("results", res.data)
    row = next(item for item in items if item["id"] == product.pk)
    assert row["affiliate_summary"] == {"best_price_sar": "180.00", "offer_count": 1}
    assert row["best_original_price_sar"] == "240.00"
