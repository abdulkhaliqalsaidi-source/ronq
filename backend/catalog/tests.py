import pytest
from decimal import Decimal
from rest_framework.test import APIClient
from catalog.models import (
    Brand,
    Category,
    Collection,
    Product,
    ProductVariant,
    BookMetadata,
    ProductBundle,
    BundleItem,
    WarrantyPlan,
)
from core.models import TaxClass


@pytest.mark.django_db
class TestCatalogEndpoints:
    def setup_method(self):
        self.client = APIClient()
        self.tax = TaxClass.objects.create(name="ضريبة 15%", code="VAT15", rate=Decimal("15.00"), is_default=True)
        self.brand_apple = Brand.objects.create(name="أبل", name_en="Apple", slug="apple", is_featured=True)
        self.cat_electronics = Category.objects.create(name="إلكترونيات", slug="electronics", is_active=True, sort_order=1)
        self.cat_phones = Category.objects.create(
            name="الجوالات", slug="phones", parent=self.cat_electronics, is_active=True, sort_order=2
        )
        self.cat_books = Category.objects.create(name="الكتب", slug="books", is_active=True, sort_order=3)

        self.collection = Collection.objects.create(name="عروض نهاية الأسبوع", slug="weekend-deals", is_active=True)

        self.prod1 = Product.objects.create(
            name="آيفون 16 برو ماكس",
            name_en="iPhone 16 Pro Max",
            slug="iphone-16-pro-max",
            sku="JR-IPHONE16",
            barcode="6281001234567",
            category=self.cat_phones,
            brand=self.brand_apple,
            tax_class=self.tax,
            price=Decimal("5199.00"),
            compare_at_price=Decimal("5499.00"),
            stock_quantity=15,
            is_active=True,
            is_featured=True,
            attributes={"_primary_image": "/media/iphone.webp"},
        )
        self.collection.products.add(self.prod1)

        self.variant = ProductVariant.objects.create(
            product=self.prod1,
            title="256 جيجابايت - تيتانيوم أسود",
            sku="JR-IPHONE16-256",
            barcode="6281001234568",
            price=Decimal("5599.00"),
            stock_quantity=8,
        )

        self.prod2 = Product.objects.create(
            name="كتاب العادات الذرية",
            slug="atomic-habits",
            sku="JR-BOOK-01",
            category=self.cat_books,
            tax_class=self.tax,
            price=Decimal("65.00"),
            stock_quantity=50,
            is_active=True,
            is_best_seller=True,
            item_type=Product.ItemType.BOOK,
        )
        self.book_meta = BookMetadata.objects.create(
            product=self.prod2,
            isbn="9786035038898",
            author="جيمس كلير",
            publisher="مكتبة جرير",
            pages_count=320,
        )

    def test_list_categories(self):
        res = self.client.get("/api/v1/categories/")
        assert res.status_code == 200
        data = res.data.get("results", res.data)
        assert len(data) == 3

    def test_category_tree(self):
        res = self.client.get("/api/v1/categories/tree/")
        assert res.status_code == 200
        data = res.data.get("results", res.data)
        # Root categories (parent is null): electronics and books
        root_slugs = [c["slug"] for c in data]
        assert "electronics" in root_slugs
        electronics = next(c for c in data if c["slug"] == "electronics")
        child_slugs = [child["slug"] for child in electronics["children"]]
        assert "phones" in child_slugs

    def test_list_brands_and_filter(self):
        res = self.client.get("/api/v1/brands/?featured=1")
        assert res.status_code == 200
        data = res.data.get("results", res.data)
        assert len(data) == 1
        assert data[0]["slug"] == "apple"

    def test_list_collections(self):
        res = self.client.get("/api/v1/collections/")
        assert res.status_code == 200
        data = res.data.get("results", res.data)
        assert len(data) == 1
        assert data[0]["slug"] == "weekend-deals"
        assert data[0]["products_count"] == 1

    def test_filter_products_by_category(self):
        res = self.client.get("/api/v1/products/?category=phones")
        assert res.status_code == 200
        data = res.data.get("results", res.data)
        assert len(data) == 1
        assert data[0]["slug"] == "iphone-16-pro-max"

    def test_filter_products_by_brand(self):
        res = self.client.get("/api/v1/products/?brand=apple")
        assert res.status_code == 200
        data = res.data.get("results", res.data)
        assert len(data) == 1
        assert data[0]["slug"] == "iphone-16-pro-max"

    def test_filter_products_by_collection(self):
        res = self.client.get("/api/v1/products/?collection=weekend-deals")
        assert res.status_code == 200
        data = res.data.get("results", res.data)
        assert len(data) == 1
        assert data[0]["slug"] == "iphone-16-pro-max"

    def test_search_products(self):
        res = self.client.get("/api/v1/products/?search=العادات")
        assert res.status_code == 200
        data = res.data.get("results", res.data)
        assert len(data) == 1
        assert data[0]["slug"] == "atomic-habits"

    def test_retrieve_product_detail_with_variants_and_books(self):
        res = self.client.get(f"/api/v1/products/{self.prod1.slug}/")
        assert res.status_code == 200
        assert res.data["name"] == "آيفون 16 برو ماكس"
        assert Decimal(str(res.data["price"])) == Decimal("5199.00")
        assert res.data["brand"]["name"] == "أبل"
        assert len(res.data["variants"]) == 1
        assert res.data["variants"][0]["sku"] == "JR-IPHONE16-256"

        # Check book detail
        book_res = self.client.get(f"/api/v1/products/{self.prod2.slug}/")
        assert book_res.status_code == 200
        assert book_res.data["book_details"]["author"] == "جيمس كلير"
        assert book_res.data["book_details"]["isbn"] == "9786035038898"

    def test_search_suggest(self):
        res = self.client.get("/api/v1/search/suggest/?q=آيفون")
        assert res.status_code == 200
        assert len(res.data["products"]) == 1
        assert res.data["products"][0]["slug"] == "iphone-16-pro-max"

    def test_catalog_facets(self):
        res = self.client.get("/api/v1/catalog/facets/?category=phones")
        assert res.status_code == 200
        assert "brands" in res.data
        assert "price_range" in res.data
        assert "availability" in res.data
        assert res.data["availability"]["in_stock"] == 1

    def test_product_bundles_and_warranties(self):
        # 1. Create Warranty Plan
        plan = WarrantyPlan.objects.create(
            name="حماية جرير الشاملة",
            category=self.cat_phones,
            duration_months=24,
            price=Decimal("299.00"),
            coverage_details="تغطية كاملة ضد الكسر والحوادث العرضية",
        )
        detail_res = self.client.get(f"/api/v1/products/{self.prod1.slug}/")
        assert detail_res.status_code == 200
        assert len(detail_res.data["warranty_plans"]) == 1
        assert detail_res.data["warranty_plans"][0]["name"] == "حماية جرير الشاملة"

        # 2. Create Bundle
        bundle = ProductBundle.objects.create(
            name="باقة آيفون المتكاملة",
            slug="iphone-complete-pack",
            bundle_price=Decimal("5399.00"),
            original_price=Decimal("5698.00"),
            is_active=True,
        )
        BundleItem.objects.create(bundle=bundle, product=self.prod1, quantity=1)

        bundles_res = self.client.get("/api/v1/bundles/")
        assert bundles_res.status_code == 200
        assert len(bundles_res.data.get("results", bundles_res.data)) == 1

        bundle_detail = self.client.get(f"/api/v1/bundles/{bundle.slug}/")
        assert bundle_detail.status_code == 200
        assert bundle_detail.data["name"] == "باقة آيفون المتكاملة"
        assert len(bundle_detail.data["items"]) == 1
        assert bundle_detail.data["savings_amount"] == "299.00"

    def test_bulk_export_and_import(self):
        from django.contrib.auth import get_user_model
        from django.core.files.uploadedfile import SimpleUploadedFile
        User = get_user_model()
        admin_user = User.objects.create_superuser("admin_catalog", "admin@jarir.com", "pass123")
        self.client.force_authenticate(user=admin_user)

        # 1. Export CSV
        export_res = self.client.get("/api/v1/catalog/bulk/export/")
        assert export_res.status_code == 200
        assert export_res["Content-Type"].startswith("text/csv")
        csv_content = export_res.content.decode("utf-8-sig")
        assert "sku" in csv_content
        assert self.prod1.sku in csv_content

        # 2. Import CSV updating stock and price
        update_csv = f"sku,price,stock_quantity\n{self.prod1.sku},4999.00,55\n"
        upload_file = SimpleUploadedFile("update.csv", update_csv.encode("utf-8"), content_type="text/csv")
        import_res = self.client.post("/api/v1/catalog/bulk/import/", {"file": upload_file}, format="multipart")
        assert import_res.status_code == 200
        assert import_res.data["updated"] == 1

        self.prod1.refresh_from_db()
        assert self.prod1.price == Decimal("4999.00")
        assert self.prod1.stock_quantity == 55


