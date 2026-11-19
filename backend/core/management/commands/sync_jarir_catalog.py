"""Import the saved Jarir homepage snapshot into the live Django catalog."""
import json
import re
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from catalog.models import (
    AttributeDefinition,
    BookMetadata,
    Brand,
    Category,
    Collection,
    Product,
    ProductAttributeValue,
    ProductVariant,
)
from core.models import FAQItem, HeroBanner, PromoBanner, StaticPage, StoreSettings, TaxClass
from delivery.models import Zone
from payments.models import PaymentMethod


PROJECT_ROOT = Path(__file__).resolve().parents[4]
SNAPSHOT_PATH = PROJECT_ROOT / "frontend" / "src" / "data" / "jarirHome.json"
SUPPLEMENT_PATH = PROJECT_ROOT / "frontend" / "src" / "data" / "jarirSupplement.json"

BRAND_DEFINITIONS = [
    {"name": "أبل", "name_en": "Apple", "slug": "apple", "is_featured": True, "aliases": ("ابل", "آبل", "apple")},
    {"name": "سامسونج", "name_en": "Samsung", "slug": "samsung", "is_featured": True, "aliases": ("سامسونج", "samsung")},
    {"name": "مايكروسوفت", "name_en": "Microsoft", "slug": "microsoft", "is_featured": True, "aliases": ("مايكروسوفت", "microsoft")},
    {"name": "شاومي", "name_en": "Xiaomi", "slug": "xiaomi", "is_featured": True, "aliases": ("شاومي", "xiaomi", "mi")},
    {"name": "هواوي", "name_en": "Huawei", "slug": "huawei", "is_featured": True, "aliases": ("هواوي", "huawei")},
    {"name": "بيلكن", "name_en": "Belkin", "slug": "belkin", "is_featured": False, "aliases": ("بيلكن", "belkin")},
    {"name": "روكو", "name_en": "Roco", "slug": "roco", "is_featured": True, "aliases": ("روكو", "roco")},
    {"name": "تيكبيك", "name_en": "Techpick", "slug": "techpick", "is_featured": False, "aliases": ("تيكبيك", "techpick")},
    {"name": "وينزور", "name_en": "Winsor", "slug": "winsor", "is_featured": False, "aliases": ("وينزور", "وينسر", "winsor")},
    {"name": "إتش بي", "name_en": "HP", "slug": "hp", "is_featured": True, "aliases": ("اتش بي", "إتش بي", "hp")},
    {"name": "إل جي", "name_en": "LG", "slug": "lg", "is_featured": False, "aliases": ("ال جي", "إل جي", "lg")},
    {"name": "هونر", "name_en": "Honor", "slug": "honor", "is_featured": True, "aliases": ("هونر", "honor")},
    {"name": "سوني", "name_en": "Sony", "slug": "sony", "is_featured": True, "aliases": ("سوني", "sony", "playstation")},
    {"name": "لينوفو", "name_en": "Lenovo", "slug": "lenovo", "is_featured": True, "aliases": ("لينوفو", "lenovo")},
    {"name": "أسوس", "name_en": "Asus", "slug": "asus", "is_featured": True, "aliases": ("اسوس", "أسوس", "asus")},
    {"name": "أتريوم", "name_en": "Atrium", "slug": "atrium", "is_featured": False, "aliases": ("اتريوم", "أتريوم", "atrium")},
]

BRAND_LOGOS = {
    "apple": "/assets/jarir/Brand-Apple.png",
    "samsung": "/assets/jarir/Brand-Samsung.png",
    "microsoft": "/assets/jarir/Brand-Microsoft.png",
    "xiaomi": "/assets/jarir/Brand-mi.png",
    "huawei": "/assets/jarir/Brand-Huawei.png",
    "belkin": "/assets/jarir/Brand-Belkin.png",
    "roco": "/assets/jarir/Brand-Roco.png",
    "techpick": "/assets/jarir/Brand-Techpick.png",
    "winsor": "/assets/jarir/Brand-Winsor.png",
    "hp": "/assets/jarir/Brand-HP.png",
    "lg": "/assets/jarir/Brand-LG.png",
    "honor": "/assets/jarir/Brand-Honor.png",
    "sony": "/assets/jarir/Brand-Sony.png",
    "lenovo": "/assets/jarir/Brand-Lenovo.png",
    "asus": "/assets/jarir/Brand-Asus.png",
    "atrium": "/assets/jarir/Brand-Atrium.png",
}


def brand_entry_for(name: str):
    normalized = name.casefold()
    for b in BRAND_DEFINITIONS:
        if any(alias.casefold() in normalized for alias in b["aliases"]):
            return b
    return None


def specifications_for(item):
    name = item["name"]
    specs = {"رقم المنتج": str(item["id"])}
    b = brand_entry_for(name)
    if b:
        specs["العلامة التجارية"] = b["name"]

    capacity = re.search(r"(\d+(?:\.\d+)?)\s*(جيجابايت|GB|تيرابايت|TB|مللي أمبير|mAh|لتر)", name, re.IGNORECASE)
    if capacity:
        specs["السعة"] = f"{capacity.group(1)} {capacity.group(2)}"

    ram = re.search(r"(\d+)\s*(?:جيجابايت\s*رام|GB\s*RAM)", name, re.IGNORECASE)
    if ram:
        specs["الذاكرة العشوائية"] = f"{ram.group(1)} جيجابايت"

    screen = re.search(r"(\d+(?:\.\d+)?)\s*(?:بوصة|inch)", name, re.IGNORECASE)
    if screen:
        specs["حجم الشاشة"] = f"{screen.group(1)} بوصة"

    network = re.search(r"\b(5G\+?|4G LTE|4G|Wi-Fi|Bluetooth|USB-C|USB)\b", name, re.IGNORECASE)
    if network:
        specs["الاتصال"] = network.group(1)

    for color in ("أسود", "اسود", "أبيض", "ابيض", "رمادي", "فضي", "ذهبي", "أزرق", "أخضر", "وردي", "شفاف"):
        if color in name:
            specs["اللون"] = color
            break

    if "مجدد" in name:
        specs["حالة المنتج"] = "مجدد"
    return specs


def category_for(name):
    name = name.casefold()
    rules = (
        ("televisions", r"تلفزيون|تلفاز|\btv\b|بوصة.*شاشة"),
        ("travel", r"حقائب?|حقيبة|شنط|شنطة|مستلزمات سفر|مجموعة حقائب"),
        ("games", r"بلايستيشن|نينتندو|إكس بوكس|اكس بوكس|ألعاب فيديو|كرسي ألعاب"),
        ("books", r"كتاب|رواية|قصص|مؤلف|تاريخ|علم|روايات|فكر"),
        ("digital-cards", r"بطاقة|بطاقات إلكترونية|بطاقات رقمية|شحن"),
        ("music", r"جيتار|بيانو|آلة موسيقية|آلات موسيقية"),
        ("arts", r"رسم|ألوان|أشغال يدوية|فرشاة فنية|لوحة فنية"),
        ("toys", r"لعبة أطفال|ألعاب أطفال|ألعاب تعليمية|دمية|ليغو|lego"),
        ("office", r"طابعة|حبر طابعة|ورق طباعة|أدوات مكتبية|قرطاسية"),
        ("school", r"مدرسي|مدرسية|دفتر|قلم رصاص|حقيبة مدرسية"),
        ("computers", r"لابتوب|كمبيوتر|حاسوب|آيباد|ايباد|تابلت|لوحة مفاتيح|ماوس"),
        ("phones", r"هاتف|جوال|آيفون|ايفون|سامسونج|هواوي|هونر|سماعات|شاحن|واقي شاشة|كاميرا|مكبر صوت|ساعة ذكية|بنك طاقة|غطاء خلفي"),
    )
    for slug, pattern in rules:
        if re.search(pattern, name, re.IGNORECASE):
            return slug
    return "phones"


class Command(BaseCommand):
    help = "مزامنة منتجات الصفحة المرجعية والكتالوج المكمل إلى قاعدة بيانات المتجر المطور"

    @transaction.atomic
    def handle(self, *args, **options):
        if not SNAPSHOT_PATH.exists():
            raise CommandError(f"لم يُعثر على ملف الصفحة المحفوظة: {SNAPSHOT_PATH}")

        snapshot = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
        supplement = (
            json.loads(SUPPLEMENT_PATH.read_text(encoding="utf-8"))
            if SUPPLEMENT_PATH.exists()
            else {"products": []}
        )
        source_categories = snapshot.get("categories", [])
        if not source_categories:
            raise CommandError("الملف المحفوظ لا يحتوي على فئات")

        # 1. Setup Standard TaxClass (15% ZATCA VAT)
        tax_class, _ = TaxClass.objects.get_or_create(
            code="VAT_15",
            defaults={"name": "ضريبة القيمة المضافة 15%", "rate": Decimal("15.00"), "is_default": True},
        )

        # 2. Setup Brands
        brands_map = {}
        for b_data in BRAND_DEFINITIONS:
            logo_path = BRAND_LOGOS.get(b_data["slug"])
            brand_obj, _ = Brand.objects.get_or_create(
                slug=b_data["slug"],
                defaults={
                    "name": b_data["name"],
                    "name_en": b_data["name_en"],
                    "is_featured": b_data["is_featured"],
                    "logo": logo_path,
                    "is_active": True,
                },
            )
            brand_obj.name = b_data["name"]
            brand_obj.name_en = b_data["name_en"]
            brand_obj.is_featured = b_data["is_featured"]
            if logo_path:
                brand_obj.logo = logo_path
            brand_obj.is_active = True
            brand_obj.save()
            brands_map[b_data["slug"]] = brand_obj

        # 3. Setup Categories (hierarchical tree support)
        Category.objects.update(is_active=False)
        Product.objects.update(is_active=False)

        categories = {}
        for position, source in enumerate(source_categories, start=1):
            category, _ = Category.objects.get_or_create(
                slug=source["slug"],
                defaults={
                    "name": source["name"],
                    "image": source.get("image"),
                    "sort_order": position,
                },
            )
            category.name = source["name"]
            category.sort_order = position
            category.is_active = True
            category.is_featured = position <= 8
            if source.get("image"):
                category.image = source["image"]
            category.save()
            categories[source["slug"]] = category

        # 4. Setup Collections
        collections_map = {}
        for coll_data in snapshot.get("collections", []):
            slug = coll_data.get("slug") or slugify(coll_data["title"], allow_unicode=True)
            coll_obj, _ = Collection.objects.get_or_create(
                slug=slug,
                defaults={"name": coll_data["title"], "is_active": True},
            )
            collections_map[slug] = coll_obj

        # 5. Group and Sync Products
        grouped = defaultdict(list)
        for collection in snapshot.get("collections", []):
            for item in collection.get("products", []):
                grouped[str(item["id"])].append(collection)

        created_count = 0
        updated_count = 0

        for external_id, col_list in grouped.items():
            item = next(
                prod
                for coll in col_list
                for prod in coll.get("products", [])
                if str(prod["id"]) == external_id
            )
            category_slug = category_for(item["name"])
            category = categories.get(category_slug, categories.get("phones"))
            slug = item.get("slug") or f"jarir-{external_id}"

            b_info = brand_entry_for(item["name"])
            brand_obj = brands_map.get(b_info["slug"]) if b_info else None

            # Determine item type
            item_type = Product.ItemType.PHYSICAL
            if category_slug == "books":
                item_type = Product.ItemType.BOOK
            elif category_slug == "digital-cards":
                item_type = Product.ItemType.DIGITAL

            price = Decimal(str(item["price"]))
            compare_price = (
                Decimal(str(item["compare_at_price"]))
                if item.get("compare_at_price") is not None
                else None
            )

            product, created = Product.objects.get_or_create(
                slug=slug,
                defaults={
                    "name": item["name"][:200],
                    "category": category,
                    "brand": brand_obj,
                    "tax_class": tax_class,
                    "price": price,
                    "compare_at_price": compare_price,
                    "stock_quantity": 10 if item.get("is_in_stock") else 0,
                    "is_active": True,
                    "item_type": item_type,
                    "sku": f"JR-{external_id}",
                    "barcode": f"628100{external_id.zfill(7)}",
                    "warranty_info": "ضمان الوكيل لمدة 24 شهراً",
                },
            )
            sku_base = f"JR-{external_id}"
            product.sku = sku_base
            product.barcode = f"628100{external_id.zfill(7)}"
            product.name = item["name"][:200]
            product.category = category
            product.brand = brand_obj
            product.tax_class = tax_class
            product.price = price
            product.compare_at_price = compare_price
            product.item_type = item_type
            product.is_active = True
            product.is_featured = any(coll.get("slug") == "weekly-deals" for coll in col_list)
            product.is_best_seller = any(coll.get("slug") == "best-sellers" for coll in col_list)
            product.rating_cache = Decimal("4.80")
            product.reviews_count_cache = 12

            product.attributes = {
                **specifications_for(item),
                "_primary_image": item.get("primary_image", ""),
                "_source_url": item.get("externalUrl", ""),
                "_source_id": external_id,
                "_category_slug": category_slug,
                "_brand": b_info["name"] if b_info else "",
                "_collections": sorted({coll.get("slug", "") for coll in col_list}),
            }
            if created:
                product.stock_quantity = 15 if item.get("is_in_stock") else 0
                created_count += 1
            else:
                updated_count += 1
            product.save()

            # Link collections
            for coll in col_list:
                coll_slug = coll.get("slug") or slugify(coll["title"], allow_unicode=True)
                if coll_slug in collections_map:
                    collections_map[coll_slug].products.add(product)

            # Create Book metadata if book
            if item_type == Product.ItemType.BOOK:
                BookMetadata.objects.update_or_create(
                    product=product,
                    defaults={
                        "isbn": f"978603{external_id.zfill(7)}",
                        "author": "إصدارات مكتبة جرير",
                        "publisher": "مكتبة جرير للنشر والترجمة",
                        "language": "العربية",
                        "pages_count": 320,
                        "cover_type": "غلاف ورقي",
                    },
                )

        # 6. Ensure Jarir Bestseller Books exist
        books_category = categories.get("books")
        if books_category and not BookMetadata.objects.exists():
            jarir_books = [
                {
                    "name": "كتاب قوة العادات - تشارلز دويج",
                    "slug": "the-power-of-habit",
                    "price": Decimal("55.00"),
                    "compare_at_price": Decimal("65.00"),
                    "author": "تشارلز دويج",
                    "publisher": "مكتبة جرير",
                    "isbn": "9786035038898",
                    "pages": 390,
                },
                {
                    "name": "كتاب الأب الغني والأب الفقير - روبرت كيوساكي",
                    "slug": "rich-dad-poor-dad",
                    "price": Decimal("48.00"),
                    "compare_at_price": Decimal("58.00"),
                    "author": "روبرت كيوساكي",
                    "publisher": "مكتبة جرير",
                    "isbn": "9786035038904",
                    "pages": 336,
                },
                {
                    "name": "كتاب عقدك النفسية سجنك الأبدي - د. يوسف الحسني",
                    "slug": "psychological-contracts",
                    "price": Decimal("60.00"),
                    "compare_at_price": None,
                    "author": "د. يوسف الحسني",
                    "publisher": "مكتبة جرير",
                    "isbn": "9786035038911",
                    "pages": 288,
                },
            ]
            for b_item in jarir_books:
                book_prod, _ = Product.objects.update_or_create(
                    slug=b_item["slug"],
                    defaults={
                        "name": b_item["name"],
                        "category": books_category,
                        "tax_class": tax_class,
                        "price": b_item["price"],
                        "compare_at_price": b_item["compare_at_price"],
                        "stock_quantity": 25,
                        "is_active": True,
                        "is_best_seller": True,
                        "item_type": Product.ItemType.BOOK,
                        "sku": f"JR-BOOK-{b_item['slug'][:10]}",
                        "barcode": b_item["isbn"],
                        "description": f"أحد أكثر الكتب مبيعاً في مكتبة جرير: {b_item['name']}",
                    },
                )
                BookMetadata.objects.update_or_create(
                    product=book_prod,
                    defaults={
                        "isbn": b_item["isbn"],
                        "author": b_item["author"],
                        "publisher": b_item["publisher"],
                        "language": "العربية",
                        "pages_count": b_item["pages"],
                        "cover_type": "غلاف مقوى",
                    },
                )


            # Create sample variants for phones/laptops
            if category_slug in ("phones", "computers"):
                ProductVariant.objects.update_or_create(
                    sku=f"{sku_base}-128",
                    defaults={
                        "product": product,
                        "title": "128 جيجابايت",
                        "barcode": f"{product.barcode}1",
                        "price": product.price,
                        "stock_quantity": 10,
                        "attributes": {"سعة التخزين": "128 جيجابايت"},
                    },
                )
                ProductVariant.objects.update_or_create(
                    sku=f"{sku_base}-256",
                    defaults={
                        "product": product,
                        "title": "256 جيجابايت",
                        "barcode": f"{product.barcode}2",
                        "price": product.price + Decimal("400.00"),
                        "compare_at_price": (product.compare_at_price + Decimal("400.00")) if product.compare_at_price else None,
                        "stock_quantity": 8,
                        "attributes": {"سعة التخزين": "256 جيجابايت"},
                    },
                )

        # 6. Setup Store CMS: Hero Banners, Static Pages, FAQs
        hero_slides = snapshot.get("heroSlides", [])
        if hero_slides:
            for idx, slide in enumerate(hero_slides, start=1):
                img_path = slide.get("image", "")
                alt_raw = slide.get("alt", "")
                link = "/brand/apple" if idx == 1 else ("/category/phones" if idx == 2 else "/category/all")
                clean_title = (
                    alt_raw.replace("mb_ksa_", "")
                    .replace("_ar1", "")
                    .replace("_ar", "")
                    .replace("mb-", "")
                    .replace("-ar", "")
                    .replace("_", " ")
                    .strip()
                    .title()
                )
                HeroBanner.objects.update_or_create(
                    id=idx,
                    defaults={
                        "title": clean_title or f"عروض جرير الترويجية {idx}",
                        "subtitle": "عروض وخصومات حصرية بأفضل الأسعار وبضمان سنتين",
                        "image_desktop": img_path,
                        "image_mobile": img_path,
                        "link_url": link,
                        "badge_text": "عرض مميز",
                        "sort_order": idx,
                        "is_active": True,
                    },
                )

        if not StaticPage.objects.exists():
            StaticPage.objects.create(
                title="من نحن",
                title_en="About Us",
                slug="about-us",
                content="مكتبة جرير هي الوجهة الأولى في المملكة العربية السعودية للكتب، الأجهزة الإلكترونية، واللوازم المدرسية والمكتبية منذ أكثر من 40 عاماً.",
                is_published=True,
            )
            StaticPage.objects.create(
                title="سياسة الاستبدال والاسترجاع",
                title_en="Return & Exchange Policy",
                slug="returns-policy",
                content="يحق للعميل استرجاع أو استبدال المنتجات خلال 3 أيام من تاريخ الاستلام، بشرط أن تكون بحالتها الأصلية مع الفاتورة.",
                is_published=True,
            )
            StaticPage.objects.create(
                title="سياسة الضمان والصيانة",
                title_en="Warranty & Repairs",
                slug="warranty-policy",
                content="جميع الأجهزة الإلكترونية المشمولة بالضمان مضمونة من الوكيل المعتمد لمدة 24 شهراً وفقاً لأنظمة وزارة التجارة.",
                is_published=True,
            )

        if not FAQItem.objects.exists():
            FAQItem.objects.create(
                category="الطلبات والتوصيل",
                question="ما هي مدة التوصيل داخل المملكة؟",
                answer="يتم توصيل الطلبات خلال 24 إلى 48 ساعة داخل المدن الرئيسية، وخلال 3 إلى 5 أيام لباقي المناطق.",
                sort_order=1,
            )
            FAQItem.objects.create(
                category="الدفع",
                question="ما هي خيارات الدفع المتاحة؟",
                answer="نوفر الدفع عبر مدى، فيزا، ماستركارد، آبل باي، تابي، تمارا، والدفع عند الاستلام.",
                sort_order=2,
            )
            FAQItem.objects.create(
                category="الضمان",
                question="كيف أستفيد من ضمان الأجهزة؟",
                answer="يمكنك زيارة أي من فروع مكتبة جرير وتقديم فاتورة الشراء الإلكترونية، أو التوجه مباشرة لمركز صيانة الوكيل.",
                sort_order=3,
            )

        # 7. Core Settings
        settings = StoreSettings.get_solo()
        settings.store_name = "مكتبة جرير"
        settings.primary_color = "#D4070E"
        settings.secondary_color = "#1A2330"
        settings.currency = "SAR"
        settings.enable_delivery = True
        settings.enable_wallet_payment = True
        settings.return_policy = "استرجاع واستبدال خلال 3 أيام للأجهزة و7 أيام للكتب وفق الشروط."
        settings.save()

        self.stdout.write(self.style.SUCCESS(
            f"تمت المزامنة بنجاح: {Category.objects.count()} فئات، {Brand.objects.count()} علامات تجارية، "
            f"{Collection.objects.count()} مجموعات، {Product.objects.count()} منتجات، {ProductVariant.objects.count()} خيارات، "
            f"{BookMetadata.objects.count()} كتب."
        ))
