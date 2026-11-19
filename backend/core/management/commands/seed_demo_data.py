from decimal import Decimal
from django.core.management.base import BaseCommand
from core.models import StoreSettings
from catalog.models import Category, Product
from delivery.models import Zone
from payments.models import PaymentMethod


class Command(BaseCommand):
    help = "بذر بيانات أولية وتجريبية لسوق صنعاء"

    def handle(self, *args, **options):
        self.stdout.write("جاري تهيئة البيانات الأولية...")

        # 1. Store Settings
        settings, created = StoreSettings.objects.get_or_create(
            id=1,
            defaults={
                "store_name": "سوق صنعاء",
                "whatsapp_number": "967777123456",
                "currency": "YER",
                "return_policy": "يمكن استرجاع أو استبدال المنتجات غير التالفة خلال 24 ساعة من تاريخ الاستلام.",
                "usd_rate": Decimal("535.00"),
                "primary_color": "#1B5E20",
                "secondary_color": "#C8952A",
            },
        )
        if created:
            self.stdout.write(self.style.SUCCESS("✓ تم إنشاء إعدادات المتجر"))
        else:
            self.stdout.write("  إعدادات المتجر موجودة مسبقاً")

        # 2. Delivery Zones
        zones_data = [
            {"name": "حدة والسبعين", "country_code": "YE", "delivery_fee": Decimal("500.00"), "sort_order": 1},
            {"name": "الأصبحي وبيت بوس", "country_code": "YE", "delivery_fee": Decimal("500.00"), "sort_order": 2},
            {"name": "الحصبة والجراف", "country_code": "YE", "delivery_fee": Decimal("700.00"), "sort_order": 3},
            {"name": "شملان ومذبح", "country_code": "YE", "delivery_fee": Decimal("1000.00"), "sort_order": 4},
            {"name": "صنعاء القديمة والتحرير", "country_code": "YE", "delivery_fee": Decimal("500.00"), "sort_order": 5},
            {"name": "شعوب ودارس", "country_code": "YE", "delivery_fee": Decimal("700.00"), "sort_order": 6},
        ]
        for z in zones_data:
            zone, _ = Zone.objects.get_or_create(
                name=z["name"],
                defaults={"country_code": z["country_code"], "delivery_fee": z["delivery_fee"], "sort_order": z["sort_order"], "is_active": True},
            )
        self.stdout.write(self.style.SUCCESS(f"✓ تم التحقق من {len(zones_data)} مناطق توصيل"))

        # 3. Payment Methods
        methods_data = [
            {
                "name": "الدفع عند الاستلام (COD)",
                "type": PaymentMethod.Type.COD,
                "account_number": "",
                "instructions": "ادفع نقداً لمندوب التوصيل عند استلام الطلب ومعاينته.",
                "sort_order": 1,
            },
            {
                "name": "كريمي جوالي",
                "type": PaymentMethod.Type.WALLET,
                "account_number": "777123456",
                "instructions": "حوّل المبلغ عبر تطبيق جوالي إلى رقم الحساب أعلاه، ثم أدخل رقم الحوالة أو ارفع إشعار التحويل.",
                "sort_order": 2,
            },
            {
                "name": "جيب (Jeeb)",
                "type": PaymentMethod.Type.WALLET,
                "account_number": "771234567",
                "instructions": "حوّل عبر محفظة جيب إلى الحساب أعلاه وأرفق رقم العملية.",
                "sort_order": 3,
            },
            {
                "name": "ون كاش (OneCash)",
                "type": PaymentMethod.Type.WALLET,
                "account_number": "772345678",
                "instructions": "حوّل عبر تطبيق ون كاش إلى الحساب الموضح وأرفق رقم السند.",
                "sort_order": 4,
            },
            {
                "name": "فلوسك (Floosak)",
                "type": PaymentMethod.Type.WALLET,
                "account_number": "773456789",
                "instructions": "حوّل عبر محفظة فلوسك إلى الحساب الموضح.",
                "sort_order": 5,
            },
            {
                "name": "كاش (Cach)",
                "type": PaymentMethod.Type.WALLET,
                "account_number": "774567890",
                "instructions": "حوّل عبر محفظة كاش وأرفق رقم العملية.",
                "sort_order": 6,
            },
        ]
        for m in methods_data:
            PaymentMethod.objects.get_or_create(
                name=m["name"],
                defaults={
                    "type": m["type"],
                    "account_number": m["account_number"],
                    "instructions": m["instructions"],
                    "sort_order": m["sort_order"],
                    "is_active": True,
                },
            )
        self.stdout.write(self.style.SUCCESS(f"✓ تم التحقق من {len(methods_data)} طرق دفع"))

        # 4. Categories & Products
        categories_data = [
            {
                "name": "بن وعسل يمني",
                "slug": "coffee-and-honey",
                "sort_order": 1,
                "products": [
                    {
                        "name": "بن خولاني حرازي درجة أولى (1 كجم)",
                        "slug": "khawlani-coffee-1kg",
                        "description": "بن خولاني يمني أصيل مجفف طبيعياً، تحميص متوسط مع نكهة فاكهية وقوام غني.",
                        "price": Decimal("8500.00"),
                        "compare_at_price": Decimal("9500.00"),
                        "stock_quantity": 40,
                        "attributes": {"الوزن": "1 كجم", "المنشأ": "خولان، اليمن", "التحميص": "وسط"},
                    },
                    {
                        "name": "عسل سدر دوعني ملكي (1 كجم)",
                        "slug": "sidr-doani-honey-1kg",
                        "description": "عسل سدر دوعني نقي 100% مستخلص من أزهار السدر بوادي دوعن، غني بمضادات الأكسدة وذو جودة استثنائية.",
                        "price": Decimal("24000.00"),
                        "compare_at_price": Decimal("28000.00"),
                        "stock_quantity": 25,
                        "attributes": {"الوزن": "1 كجم", "المنشأ": "حضرموت - وادي دوعن", "النوع": "سدر ملكي"},
                    },
                    {
                        "name": "عسل سمر يمني طبيعي (1 كجم)",
                        "slug": "sumar-honey-1kg",
                        "description": "عسل شوكي طبيعي داكن اللون بنكهة عطرية دافئة، ممتاز للمناعة وللجهاز التنفسي.",
                        "price": Decimal("14000.00"),
                        "compare_at_price": Decimal("16000.00"),
                        "stock_quantity": 30,
                        "attributes": {"الوزن": "1 كجم", "المنشأ": "اليمن", "النوع": "سمر طبيعي"},
                    },
                ],
            },
            {
                "name": "بهارات ومكسرات صنعانية",
                "slug": "spices-and-nuts",
                "sort_order": 2,
                "products": [
                    {
                        "name": "خلطة بهارات الحوايج الصنعانية (500 جم)",
                        "slug": "sanaa-hawaij-spices-500g",
                        "description": "الخلطة الصنعانية التقليدية الفاخرة للشوربة والمرق والأكلات الشعبية الأصيلة مطحونة طازجة.",
                        "price": Decimal("2500.00"),
                        "compare_at_price": Decimal("3000.00"),
                        "stock_quantity": 50,
                        "attributes": {"الوزن": "500 جم", "النوع": "حوايج صنعانية"},
                    },
                    {
                        "name": "لوز خولاني محمص بلدي (1 كجم)",
                        "slug": "khawlani-roasted-almonds-1kg",
                        "description": "لوز يمني خولاني فاخر محمص بالطريقة التقليدية بدون مواد حافظة.",
                        "price": Decimal("12000.00"),
                        "compare_at_price": Decimal("13500.00"),
                        "stock_quantity": 35,
                        "attributes": {"الوزن": "1 كجم", "النوع": "لوز بلدي محمص"},
                    },
                    {
                        "name": "زبيب رازقي صعداوي درجة أولى (1 كجم)",
                        "slug": "raziqi-raisins-1kg",
                        "description": "زبيب رازقي يماني أبيض من مزارع صعدة الشهيرة، حلو المذاق وخالٍ من البذور.",
                        "price": Decimal("6000.00"),
                        "compare_at_price": Decimal("7000.00"),
                        "stock_quantity": 45,
                        "attributes": {"الوزن": "1 كجم", "النوع": "رازقي أبيض"},
                    },
                ],
            },
            {
                "name": "فضيات وعقيق يماني",
                "slug": "silver-and-agate",
                "sort_order": 3,
                "products": [
                    {
                        "name": "خاتم فضة يدوية مع فص عقيق كبدي يماني أصلي",
                        "slug": "agate-ring-silver",
                        "description": "خاتم فضة عيار 925 صناعة يدوية بصياغة صنعانية أصيلة يتوسطه فص عقيق كبدي من جبال آنس.",
                        "price": Decimal("35000.00"),
                        "compare_at_price": Decimal("40000.00"),
                        "stock_quantity": 10,
                        "attributes": {"المعدن": "فضة 925", "الحجر": "عقيق يماني كبدي أصلي", "المقاس": "قابل للتعديل"},
                    },
                    {
                        "name": "عقد فضة صنعاني تقليدي مسبوك يدوياً",
                        "slug": "traditional-silver-necklace",
                        "description": "عقد فضة أثري مطعم بحبات المرجان والعقيق بصياغة يدوية دقيقة.",
                        "price": Decimal("55000.00"),
                        "compare_at_price": Decimal("65000.00"),
                        "stock_quantity": 5,
                        "attributes": {"المعدن": "فضة يمنية أصيلة", "الوزن التقريبي": "85 جم"},
                    },
                ],
            },
            {
                "name": "ملابس وحرف تقليدية",
                "slug": "traditional-wear",
                "sort_order": 4,
                "products": [
                    {
                        "name": "جنبية يمنية صيفاني مع حزام مطرز (عسيب)",
                        "slug": "traditional-jambiya",
                        "description": "جنبية يمنية تقليدية برأس صيفاني فاخر مع غمد مذهب وحزام مقصب بالخيوط الذهبية.",
                        "price": Decimal("65000.00"),
                        "compare_at_price": Decimal("75000.00"),
                        "stock_quantity": 8,
                        "attributes": {"النوع": "جنبية مع عسيب وحزام", "الصناعة": "يدوية تقليدية"},
                    },
                    {
                        "name": "شال كشميري يماني مطرز باليد",
                        "slug": "cashmere-shawl-embroidered",
                        "description": "شال كشميري رجالي ناعم ودافئ بتطريزات صنعانية أصيلة على الأطراف.",
                        "price": Decimal("18000.00"),
                        "compare_at_price": Decimal("22000.00"),
                        "stock_quantity": 20,
                        "attributes": {"الخامة": "صوف كشميري", "التطريز": "يدوي دقيق"},
                    },
                ],
            },
        ]

        total_prods = 0
        for cat_info in categories_data:
            prods = cat_info.pop("products")
            category, _ = Category.objects.get_or_create(
                slug=cat_info["slug"],
                defaults={
                    "name": cat_info["name"],
                    "sort_order": cat_info["sort_order"],
                    "is_active": True,
                },
            )
            for p in prods:
                Product.objects.get_or_create(
                    slug=p["slug"],
                    defaults={
                        "category": category,
                        "name": p["name"],
                        "description": p["description"],
                        "price": p["price"],
                        "compare_at_price": p.get("compare_at_price"),
                        "stock_quantity": p["stock_quantity"],
                        "attributes": p.get("attributes", {}),
                        "is_active": True,
                    },
                )
                total_prods += 1

        self.stdout.write(self.style.SUCCESS(f"✓ تم التحقق من {len(categories_data)} تصنيفات و {total_prods} منتجات"))
        self.stdout.write(self.style.SUCCESS("✓ اكتمل تجهيز البيانات الأولية بنجاح!"))
