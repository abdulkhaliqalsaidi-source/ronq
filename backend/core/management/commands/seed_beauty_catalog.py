"""
Seed the database with a complete Beauty, Skincare, Supplements, Perfumes & Fashion catalog
for the Rawnaq Beauty affiliate comparison storefront.
"""
from __future__ import annotations

from decimal import Decimal

from django.core.cache import cache
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from affiliate.models import AffiliateStore, ClickLog, FeedSource, FeedSyncRun, ProductOffer
from catalog.models import Brand, Category, Collection, Product
from catalog.signals import CACHE_KEY_CATEGORY_TREE
from core.models import HeroBanner, PromoBanner, StoreSettings
from core.signals import CACHE_KEY_STORE_SETTINGS


BEAUTY_CATEGORIES: list[dict] = [
    {
        "name": "العناية بالبشرة",
        "name_en": "Skincare",
        "slug": "skincare",
        "image": "/assets/beauty/categories/skincare.svg",
        "icon_name": "mdi-bottle-tonic-outline",
        "sort_order": 1,
        "children": [
            {"name": "العناية بالوجه", "name_en": "Face Care", "slug": "face-care", "icon_name": "mdi-face-woman-shimmer-outline", "sort_order": 1},
            {"name": "العناية بالجسم", "name_en": "Body Care", "slug": "body-care", "icon_name": "mdi-human-handsup", "sort_order": 2},
            {"name": "الحماية من الشمس", "name_en": "Sun Protection", "slug": "sun-protection", "icon_name": "mdi-weather-sunny", "sort_order": 3},
        ],
    },
    {
        "name": "المكياج",
        "name_en": "Makeup",
        "slug": "makeup",
        "image": "/assets/beauty/categories/makeup.svg",
        "icon_name": "mdi-brush",
        "sort_order": 2,
        "children": [
            {"name": "مكياج الوجه", "name_en": "Face Makeup", "slug": "face-makeup", "icon_name": "mdi-brush", "sort_order": 1},
            {"name": "مكياج الشفاه", "name_en": "Lip Makeup", "slug": "lip-makeup", "icon_name": "mdi-lipstick", "sort_order": 2},
            {"name": "مكياج العيون", "name_en": "Eye Makeup", "slug": "eye-makeup", "icon_name": "mdi-eye-outline", "sort_order": 3},
        ],
    },
    {
        "name": "العطور",
        "name_en": "Perfumes",
        "slug": "perfumes",
        "image": "/assets/beauty/categories/perfumes.svg",
        "icon_name": "mdi-spray",
        "sort_order": 3,
        "children": [
            {"name": "عطور نسائية", "name_en": "Women Perfumes", "slug": "women-perfumes", "icon_name": "mdi-spray", "sort_order": 1},
            {"name": "عطور رجالية", "name_en": "Men Perfumes", "slug": "men-perfumes", "icon_name": "mdi-spray", "sort_order": 2},
            {"name": "عود وبخور", "name_en": "Oud & Incense", "slug": "oud-incense", "icon_name": "mdi-fire", "sort_order": 3},
        ],
    },
    {
        "name": "العناية بالشعر",
        "name_en": "Haircare",
        "slug": "haircare",
        "image": "/assets/beauty/categories/haircare.svg",
        "icon_name": "mdi-hair-dryer",
        "sort_order": 4,
        "children": [
            {"name": "شامبو وبلسم", "name_en": "Shampoo & Conditioner", "slug": "shampoo-conditioner", "icon_name": "mdi-bottle-tonic", "sort_order": 1},
            {"name": "تصفيف الشعر", "name_en": "Hair Styling", "slug": "hair-styling", "icon_name": "mdi-hair-dryer", "sort_order": 2},
            {"name": "علاجات الشعر", "name_en": "Hair Treatments", "slug": "hair-treatments", "icon_name": "mdi-leaf", "sort_order": 3},
        ],
    },
    {
        "name": "المكملات الغذائية",
        "name_en": "Supplements",
        "slug": "supplements",
        "image": "/assets/beauty/categories/supplements.svg",
        "icon_name": "mdi-pill",
        "sort_order": 5,
        "children": [
            {"name": "فيتامينات ومعادن", "name_en": "Vitamins & Minerals", "slug": "vitamins", "icon_name": "mdi-pill", "sort_order": 1},
            {"name": "بروتين وطاقة", "name_en": "Protein & Energy", "slug": "protein", "icon_name": "mdi-arm-flex-outline", "sort_order": 2},
            {"name": "إدارة الوزن", "name_en": "Weight Management", "slug": "weight-management", "icon_name": "mdi-scale-bathroom", "sort_order": 3},
        ],
    },
    {
        "name": "الأزياء والملابس",
        "name_en": "Fashion",
        "slug": "fashion",
        "image": "/assets/beauty/categories/fashion.svg",
        "icon_name": "mdi-tshirt-crew-outline",
        "sort_order": 6,
        "children": [
            {"name": "أزياء نسائية", "name_en": "Women Fashion", "slug": "women-fashion", "icon_name": "mdi-tshirt-crew-outline", "sort_order": 1},
            {"name": "أزياء رجالية", "name_en": "Men Fashion", "slug": "men-fashion", "icon_name": "mdi-tshirt-crew-outline", "sort_order": 2},
            {"name": "الأزياء المحتشمة", "name_en": "Modest Wear", "slug": "modest-wear", "icon_name": "mdi-hanger", "sort_order": 3},
        ],
    },
    {
        "name": "الإكسسوارات",
        "name_en": "Accessories",
        "slug": "accessories",
        "image": "/assets/beauty/categories/accessories.svg",
        "icon_name": "mdi-necklace",
        "sort_order": 7,
        "children": [
            {"name": "حقائب", "name_en": "Bags", "slug": "bags", "icon_name": "mdi-bag-personal-outline", "sort_order": 1},
            {"name": "مجوهرات", "name_en": "Jewelry", "slug": "jewelry", "icon_name": "mdi-diamond-stone", "sort_order": 2},
            {"name": "ساعات", "name_en": "Watches", "slug": "watches", "icon_name": "mdi-watch", "sort_order": 3},
        ],
    },
    {
        "name": "الأطفال والأمومة",
        "name_en": "Baby & Maternity",
        "slug": "baby-kids",
        "image": "/assets/beauty/categories/baby-kids.svg",
        "icon_name": "mdi-baby-face-outline",
        "sort_order": 8,
        "children": [
            {"name": "عناية بالطفل", "name_en": "Baby Care", "slug": "baby-care", "icon_name": "mdi-baby-bottle-outline", "sort_order": 1},
            {"name": "ملابس أطفال", "name_en": "Baby Clothing", "slug": "baby-clothing", "icon_name": "mdi-tshirt-crew-outline", "sort_order": 2},
            {"name": "صحة الأم", "name_en": "Maternity Health", "slug": "maternity-health", "icon_name": "mdi-heart-outline", "sort_order": 3},
        ],
    },
]

BEAUTY_BRANDS: list[dict] = [
    {"name": "سيفورا", "name_en": "Sephora", "slug": "sephora", "logo": "/assets/beauty/brands/sephora.svg", "is_featured": True, "sort_order": 1},
    {"name": "آي هيرب", "name_en": "iHerb", "slug": "iherb", "logo": "/assets/beauty/brands/iherb.svg", "is_featured": True, "sort_order": 2},
    {"name": "غولدن سنت", "name_en": "Golden Scent", "slug": "golden-scent", "logo": "/assets/beauty/brands/golden-scent.svg", "is_featured": True, "sort_order": 3},
    {"name": "نامشي", "name_en": "Namshi", "slug": "namshi", "logo": "/assets/beauty/brands/namshi.svg", "is_featured": True, "sort_order": 4},
    {"name": "لوريال", "name_en": "L'Oréal", "slug": "loreal", "logo": "/assets/beauty/brands/loreal.svg", "is_featured": True, "sort_order": 5},
    {"name": "ماك", "name_en": "MAC Cosmetics", "slug": "mac", "logo": "/assets/beauty/brands/mac.svg", "is_featured": True, "sort_order": 6},
    {"name": "ديور", "name_en": "Dior", "slug": "dior", "logo": "/assets/beauty/brands/dior.svg", "is_featured": True, "sort_order": 7},
    {"name": "شانيل", "name_en": "Chanel", "slug": "chanel", "logo": "/assets/beauty/brands/chanel.svg", "is_featured": True, "sort_order": 8},
    {"name": "نيفيا", "name_en": "Nivea", "slug": "nivea", "logo": "/assets/beauty/brands/nivea.svg", "is_featured": True, "sort_order": 9},
    {"name": "لاروش بوزيه", "name_en": "La Roche-Posay", "slug": "la-roche-posay", "logo": "/assets/beauty/brands/la-roche-posay.svg", "is_featured": True, "sort_order": 10},
    {"name": "سيتافيل", "name_en": "Cetaphil", "slug": "cetaphil", "logo": "/assets/beauty/brands/cetaphil.svg", "is_featured": True, "sort_order": 11},
    {"name": "ماي بروتين", "name_en": "Myprotein", "slug": "myprotein", "logo": "/assets/beauty/brands/myprotein.svg", "is_featured": True, "sort_order": 12},
    {"name": "هودا بيوتي", "name_en": "Huda Beauty", "slug": "huda-beauty", "logo": "/assets/beauty/brands/huda-beauty.svg", "is_featured": True, "sort_order": 13},
    {"name": "نارس", "name_en": "NARS", "slug": "nars", "logo": "/assets/beauty/brands/nars.svg", "is_featured": True, "sort_order": 14},
    {"name": "شارلوت تيلبوري", "name_en": "Charlotte Tilbury", "slug": "charlotte-tilbury", "logo": "/assets/beauty/brands/charlotte-tilbury.svg", "is_featured": True, "sort_order": 15},
    {"name": "فلورمار", "name_en": "Flormar", "slug": "flormar", "logo": "/assets/beauty/brands/flormar.svg", "is_featured": False, "sort_order": 16},
]

AFFILIATE_STORES: list[dict] = [
    {
        "name": "غولدن سنت",
        "slug": "golden-scent",
        "merchant_key": "golden-scent",
        "network": "direct",
        "website_url": "https://www.goldenscent.com",
        "allowed_domains": ["goldenscent.com", "www.goldenscent.com"],
        "price_freshness_hours": 48,
    },
    {
        "name": "سيفورا السعودية",
        "slug": "sephora-sa",
        "merchant_key": "sephora-sa",
        "network": "direct",
        "website_url": "https://www.sephora.com",
        "allowed_domains": ["sephora.com", "www.sephora.com"],
        "price_freshness_hours": 48,
    },
    {
        "name": "آي هيرب",
        "slug": "iherb",
        "merchant_key": "iherb",
        "network": "admitad",
        "website_url": "https://www.iherb.com",
        "allowed_domains": ["iherb.com", "www.iherb.com"],
        "price_freshness_hours": 72,
    },
    {
        "name": "نامشي",
        "slug": "namshi",
        "merchant_key": "namshi",
        "network": "arabclicks",
        "website_url": "https://www.namshi.com",
        "allowed_domains": ["namshi.com", "www.namshi.com"],
        "price_freshness_hours": 48,
    },
]

BEAUTY_PRODUCTS: list[dict] = [
    # --- Skincare ---
    {
        "category": "face-care",
        "brand": "la-roche-posay",
        "name": "لاروش بوزيه سيروم فيتامين سي النقي 30 مل",
        "name_en": "La Roche-Posay Pure Vitamin C10 Serum 30ml",
        "slug": "la-roche-posay-vit-c-serum-30ml",
        "image": "/assets/beauty/products/serum.svg",
        "price": Decimal("245.00"),
        "compare_at_price": Decimal("295.00"),
        "attributes": {"نوع البشرة": "جميع أنواع البشرة", "الحجم": "30 مل", "الفائدة": "إشراق ومقاومة التجاعيد"},
        "is_featured": True,
        "is_best_seller": True,
        "rating_cache": Decimal("4.80"),
        "reviews_count_cache": 34,
        "description": "سيروم مركّز بفيتامين C الخالص 10% لتفتيح البشرة وتوحيد لونها وتقليل الخطوط الدقيقة.",
        "offers": [
            {"store": "golden-scent", "price": Decimal("229.00"), "original": Decimal("295.00"), "coupon": "RAWNAQ10", "coupon_desc": "خصم إضافي 10% على العناية بالبشرة", "url": "https://www.goldenscent.com/la-roche-posay-vitamin-c-serum"},
            {"store": "sephora-sa", "price": Decimal("249.00"), "original": Decimal("295.00"), "url": "https://www.sephora.com/sa/en/product/la-roche-posay-vitamin-c-serum"},
        ],
    },
    {
        "category": "face-care",
        "brand": "cetaphil",
        "name": "سيتافيل غسول البشرة اللطيف 500 مل",
        "name_en": "Cetaphil Gentle Skin Cleanser 500ml",
        "slug": "cetaphil-gentle-cleanser-500ml",
        "image": "/assets/beauty/products/cleanser.svg",
        "price": Decimal("89.00"),
        "compare_at_price": Decimal("105.00"),
        "attributes": {"نوع البشرة": "بشرة حساسة وجافة", "الحجم": "500 مل", "الفائدة": "تنظيف لطيف بدون جفاف"},
        "is_featured": False,
        "is_best_seller": True,
        "rating_cache": Decimal("4.90"),
        "reviews_count_cache": 52,
        "description": "غسول خالٍ من الصابون والعطور، يزيل الشوائب بلطف مع الحفاظ على حاجز الرطوبة الطبيعي.",
        "offers": [
            {"store": "iherb", "price": Decimal("79.00"), "original": Decimal("105.00"), "coupon": "CARE5", "coupon_desc": "خصم 5% على منتجات آي هيرب", "url": "https://www.iherb.com/pr/cetaphil-gentle-skin-cleanser"},
            {"store": "golden-scent", "price": Decimal("89.00"), "original": Decimal("105.00"), "url": "https://www.goldenscent.com/cetaphil-gentle-skin-cleanser"},
        ],
    },
    {
        "category": "face-care",
        "brand": "cetaphil",
        "name": "سيتافيل كريم الترطيب المكثف 250 جم",
        "name_en": "Cetaphil Moisturising Cream 250g",
        "slug": "cetaphil-moisturising-cream-250ml",
        "image": "/assets/beauty/products/cream.svg",
        "price": Decimal("95.00"),
        "compare_at_price": Decimal("115.00"),
        "attributes": {"نوع البشرة": "بشرة جافة وحساسة", "الحجم": "250 جم", "الفائدة": "ترطيب 48 ساعة"},
        "is_featured": False,
        "is_best_seller": True,
        "rating_cache": Decimal("4.75"),
        "reviews_count_cache": 28,
        "description": "كريم غني بالنياسيناميد والبانثينول لترطيب مكثف يدوم 48 ساعة.",
        "offers": [
            {"store": "iherb", "price": Decimal("84.00"), "original": Decimal("115.00"), "url": "https://www.iherb.com/pr/cetaphil-moisturising-cream"},
        ],
    },
    {
        "category": "sun-protection",
        "brand": "la-roche-posay",
        "name": "لاروش بوزيه أنتيليوس واقي شمس فلويد SPF50+ 50 مل",
        "name_en": "La Roche-Posay Anthelios UVMUNE 400 Invisible Fluid SPF50+ 50ml",
        "slug": "lrp-anthelios-spf50-50ml",
        "image": "/assets/beauty/products/sunscreen.svg",
        "price": Decimal("185.00"),
        "compare_at_price": Decimal("210.00"),
        "attributes": {"نوع البشرة": "مختلطة ودهنية وحساسة", "الحجم": "50 مل", "عامل الحماية": "SPF50+"},
        "is_featured": True,
        "is_best_seller": False,
        "rating_cache": Decimal("4.85"),
        "reviews_count_cache": 41,
        "description": "واقي شمس شفاف خفيف للغاية لا يترك أثراً أبيض مع حماية عالية ضد أشعة UVA الطويلة.",
        "offers": [
            {"store": "golden-scent", "price": Decimal("169.00"), "original": Decimal("210.00"), "url": "https://www.goldenscent.com/la-roche-posay-anthelios"},
            {"store": "iherb", "price": Decimal("178.00"), "original": Decimal("210.00"), "url": "https://www.iherb.com/pr/la-roche-posay-anthelios"},
        ],
    },
    {
        "category": "body-care",
        "brand": "nivea",
        "name": "نيفيا لوشن الجسم بزبدة الكاكاو وفيتامين E 400 مل",
        "name_en": "Nivea Cocoa Butter Body Lotion 400ml",
        "slug": "nivea-cocoa-butter-body-lotion-400ml",
        "image": "/assets/beauty/products/lotion.svg",
        "price": Decimal("49.00"),
        "compare_at_price": Decimal("59.00"),
        "attributes": {"الحجم": "400 مل", "الرائحة": "زبدة الكاكاو", "الفائدة": "تغذية وإشراقة للجسم"},
        "is_featured": False,
        "is_best_seller": False,
        "rating_cache": Decimal("4.60"),
        "reviews_count_cache": 19,
        "description": "لوشن مرطب للجسم بتركيبة زبدة الكاكاو الغنية لنعومة تدوم طوال اليوم.",
        "offers": [
            {"store": "golden-scent", "price": Decimal("42.00"), "original": Decimal("59.00"), "url": "https://www.goldenscent.com/nivea-cocoa-butter"},
        ],
    },
    # --- Makeup ---
    {
        "category": "face-makeup",
        "brand": "huda-beauty",
        "name": "هودا بيوتي فاونديشن GloWish المضيء 30 مل",
        "name_en": "Huda Beauty GloWish Luminous Foundation 30ml",
        "slug": "huda-beauty-glowish-foundation-30ml",
        "image": "/assets/beauty/products/foundation.svg",
        "price": Decimal("215.00"),
        "compare_at_price": Decimal("245.00"),
        "attributes": {"درجة اللون": "Medium Warm", "التغطية": "خفيفة إلى متوسطة", "الحجم": "30 مل"},
        "is_featured": True,
        "is_best_seller": False,
        "rating_cache": Decimal("4.70"),
        "reviews_count_cache": 22,
        "description": "كريم أساس يمنح البشرة إشراقة ندية طبيعية مع مستخلصات العناية بالبشرة.",
        "offers": [
            {"store": "sephora-sa", "price": Decimal("199.00"), "original": Decimal("245.00"), "url": "https://www.sephora.com/sa/en/product/huda-beauty-glowish-foundation"},
            {"store": "namshi", "price": Decimal("209.00"), "original": Decimal("245.00"), "coupon": "GLOW15", "coupon_desc": "خصم 15% على المكياج", "url": "https://www.namshi.com/huda-beauty-glowish"},
        ],
    },
    {
        "category": "face-makeup",
        "brand": "nars",
        "name": "نارس فاونديشن ناتورال رادينت طويل الثبات 30 مل",
        "name_en": "NARS Natural Radiant Longwear Foundation 30ml",
        "slug": "nars-natural-radiant-foundation-30ml",
        "image": "/assets/beauty/products/foundation.svg",
        "price": Decimal("255.00"),
        "compare_at_price": Decimal("285.00"),
        "attributes": {"درجة اللون": "Syracuse", "التغطية": "كاملة وطبيعية", "الحجم": "30 مل"},
        "is_featured": False,
        "is_best_seller": False,
        "rating_cache": Decimal("4.85"),
        "reviews_count_cache": 17,
        "description": "فاونديشن خفيف يدوم حتى 16 ساعة بلمسة مشرقة خالية من الثقل.",
        "offers": [
            {"store": "sephora-sa", "price": Decimal("249.00"), "original": Decimal("285.00"), "url": "https://www.sephora.com/sa/en/product/nars-natural-radiant-foundation"},
        ],
    },
    {
        "category": "lip-makeup",
        "brand": "charlotte-tilbury",
        "name": "شارلوت تيلبوري أحمر شفاه مات ريفولوشن — بيلو توك",
        "name_en": "Charlotte Tilbury Matte Revolution Lipstick - Pillow Talk",
        "slug": "charlotte-tilbury-matte-revolution-lipstick",
        "image": "/assets/beauty/products/lipstick.svg",
        "price": Decimal("179.00"),
        "compare_at_price": Decimal("199.00"),
        "attributes": {"درجة اللون": "Pillow Talk", "النوع": "مات مخملي", "الوزن": "3.5 جم"},
        "is_featured": True,
        "is_best_seller": False,
        "rating_cache": Decimal("4.95"),
        "reviews_count_cache": 64,
        "description": "أحمر شفاه مطفي بمستخلصات الأوركيد واللبيد للشفاه الممتلئة والناعمة.",
        "offers": [
            {"store": "sephora-sa", "price": Decimal("175.00"), "original": Decimal("199.00"), "url": "https://www.sephora.com/sa/en/product/charlotte-tilbury-pillow-talk"},
            {"store": "golden-scent", "price": Decimal("179.00"), "original": Decimal("199.00"), "url": "https://www.goldenscent.com/charlotte-tilbury-matte-lipstick"},
        ],
    },
    {
        "category": "lip-makeup",
        "brand": "mac",
        "name": "ماك أحمر شفاه مات روبي وو 3 جم",
        "name_en": "MAC Matte Lipstick Ruby Woo 3g",
        "slug": "mac-matte-lipstick-ruby-woo",
        "image": "/assets/beauty/products/lipstick.svg",
        "price": Decimal("139.00"),
        "compare_at_price": Decimal("155.00"),
        "attributes": {"درجة اللون": "Ruby Woo", "النوع": "مات كلاسيكي", "الوزن": "3 جم"},
        "is_featured": False,
        "is_best_seller": True,
        "rating_cache": Decimal("4.90"),
        "reviews_count_cache": 48,
        "description": "أشهر درجة أحمر شفاه كلاسيكية ثابتة من ماك كوزميتيكس.",
        "offers": [
            {"store": "sephora-sa", "price": Decimal("135.00"), "original": Decimal("155.00"), "url": "https://www.sephora.com/sa/en/product/mac-matte-lipstick-ruby-woo"},
            {"store": "namshi", "price": Decimal("139.00"), "original": Decimal("155.00"), "url": "https://www.namshi.com/mac-ruby-woo"},
        ],
    },
    {
        "category": "eye-makeup",
        "brand": "loreal",
        "name": "لوريال ماسكارا فوليوم مليون لاشز لتكثيف الرموش",
        "name_en": "L'Oréal Volume Million Lashes Mascara",
        "slug": "loreal-volume-expert-mascara",
        "image": "/assets/beauty/products/mascara.svg",
        "price": Decimal("69.00"),
        "compare_at_price": Decimal("85.00"),
        "attributes": {"اللون": "أسود داكن", "الفائدة": "تطويل وتكثيف بدون تكتل"},
        "is_featured": False,
        "is_best_seller": True,
        "rating_cache": Decimal("4.65"),
        "reviews_count_cache": 29,
        "description": "ماسكارا بفرشاة مرنة تفصل الرموش وتمنحها كثافة رائعة.",
        "offers": [
            {"store": "golden-scent", "price": Decimal("62.00"), "original": Decimal("85.00"), "url": "https://www.goldenscent.com/loreal-volume-expert-mascara"},
        ],
    },
    # --- Perfumes ---
    {
        "category": "women-perfumes",
        "brand": "chanel",
        "name": "شانيل نمبر 5 أو دو بارفيوم نسائي 100 مل",
        "name_en": "Chanel N°5 Eau de Parfum 100ml",
        "slug": "chanel-no5-edp-100ml",
        "image": "/assets/beauty/products/perfume-women.svg",
        "price": Decimal("895.00"),
        "compare_at_price": Decimal("980.00"),
        "attributes": {"الحجم": "100 مل", "التركيز": "Eau de Parfum", "العائلة العطرية": "زهري ألدهيدي"},
        "is_featured": True,
        "is_best_seller": False,
        "rating_cache": Decimal("4.95"),
        "reviews_count_cache": 47,
        "description": "العطر النسائي الأيقوني من شانيل بنفحات الورد والياسمين والفانيليا.",
        "offers": [
            {"store": "golden-scent", "price": Decimal("869.00"), "original": Decimal("980.00"), "coupon": "PERFUME5", "coupon_desc": "خصم 5% على العطور الفاخرة", "url": "https://www.goldenscent.com/chanel-no5-edp"},
            {"store": "sephora-sa", "price": Decimal("895.00"), "original": Decimal("980.00"), "url": "https://www.sephora.com/sa/en/product/chanel-no5-edp"},
        ],
    },
    {
        "category": "women-perfumes",
        "brand": "dior",
        "name": "ديور جادور أو دو بارفيوم نسائي 100 مل",
        "name_en": "Dior J'adore Eau de Parfum 100ml",
        "slug": "dior-jadore-edp-100ml",
        "image": "/assets/beauty/products/perfume-women.svg",
        "price": Decimal("795.00"),
        "compare_at_price": Decimal("860.00"),
        "attributes": {"الحجم": "100 مل", "التركيز": "Eau de Parfum", "العائلة العطرية": "زهري فاكهي"},
        "is_featured": False,
        "is_best_seller": True,
        "rating_cache": Decimal("4.90"),
        "reviews_count_cache": 39,
        "description": "عطر أنثوي فاخر يمزج الإيلانغ والورد الدمشقي والياسمين العربي.",
        "offers": [
            {"store": "golden-scent", "price": Decimal("765.00"), "original": Decimal("860.00"), "url": "https://www.goldenscent.com/dior-jadore-edp"},
            {"store": "sephora-sa", "price": Decimal("795.00"), "original": Decimal("860.00"), "url": "https://www.sephora.com/sa/en/product/dior-jadore-edp"},
        ],
    },
    {
        "category": "men-perfumes",
        "brand": "dior",
        "name": "ديور سوفاج أو دو تواليت رجالي 100 مل",
        "name_en": "Dior Sauvage Eau de Toilette 100ml",
        "slug": "dior-sauvage-edt-100ml",
        "image": "/assets/beauty/products/perfume-men.svg",
        "price": Decimal("695.00"),
        "compare_at_price": Decimal("750.00"),
        "attributes": {"الحجم": "100 مل", "التركيز": "Eau de Toilette", "العائلة العطرية": "فوجير خشبي"},
        "is_featured": True,
        "is_best_seller": False,
        "rating_cache": Decimal("4.90"),
        "reviews_count_cache": 71,
        "description": "عطر رجالي فواح وثابت بنفحات البرغموت والفلفل الأسود والأمبروكسان.",
        "offers": [
            {"store": "golden-scent", "price": Decimal("665.00"), "original": Decimal("750.00"), "url": "https://www.goldenscent.com/dior-sauvage-edt"},
            {"store": "sephora-sa", "price": Decimal("689.00"), "original": Decimal("750.00"), "url": "https://www.sephora.com/sa/en/product/dior-sauvage-edt"},
        ],
    },
    {
        "category": "oud-incense",
        "brand": "golden-scent",
        "name": "عود العنبر الملكي — بخور عربي فاخر 50 جم",
        "name_en": "Royal Amber Oud Arabic Incense 50g",
        "slug": "royal-amber-oud-incense-50g",
        "image": "/assets/beauty/products/oud.svg",
        "price": Decimal("145.00"),
        "compare_at_price": Decimal("175.00"),
        "attributes": {"الوزن": "50 جم", "الرائحة": "عنبر وعود كمبودي", "المنشأ": "خليجي"},
        "is_featured": False,
        "is_best_seller": False,
        "rating_cache": Decimal("4.80"),
        "reviews_count_cache": 15,
        "description": "بخور عربي أصيل بمزيج دافئ من العنبر والمسك وخشب العود الفاخر.",
        "offers": [
            {"store": "golden-scent", "price": Decimal("135.00"), "original": Decimal("175.00"), "url": "https://www.goldenscent.com/royal-amber-oud-incense"},
        ],
    },
    # --- Haircare ---
    {
        "category": "shampoo-conditioner",
        "brand": "loreal",
        "name": "لوريال بروفيسيونال شامبو أبسولوت ريبير 300 مل",
        "name_en": "L'Oréal Serie Expert Absolut Repair Shampoo 300ml",
        "slug": "loreal-absolut-repair-shampoo-300ml",
        "image": "/assets/beauty/products/shampoo.svg",
        "price": Decimal("119.00"),
        "compare_at_price": Decimal("135.00"),
        "attributes": {"نوع الشعر": "تالف ومتقصف", "الحجم": "300 مل", "المكونات": "الكينوا الذهبية والبروتين"},
        "is_featured": False,
        "is_best_seller": True,
        "rating_cache": Decimal("4.75"),
        "reviews_count_cache": 25,
        "description": "شامبو احترافي يعيد بناء ألياف الشعر التالف ويمنحه لمعاناً صحياً.",
        "offers": [
            {"store": "golden-scent", "price": Decimal("105.00"), "original": Decimal("135.00"), "url": "https://www.goldenscent.com/loreal-absolut-repair-shampoo"},
        ],
    },
    {
        "category": "hair-treatments",
        "brand": "loreal",
        "name": "لوريال إلفيف سيروم الزيوت الثمينة للشعر 100 مل",
        "name_en": "L'Oréal Extraordinary Oil Hair Serum 100ml",
        "slug": "loreal-extraordinary-oil-serum-100ml",
        "image": "/assets/beauty/products/hair-serum.svg",
        "price": Decimal("95.00"),
        "compare_at_price": Decimal("115.00"),
        "attributes": {"الحجم": "100 مل", "نوع الشعر": "جميع أنواع الشعر", "الفائدة": "حماية من الحرارة ولمعان"},
        "is_featured": False,
        "is_best_seller": False,
        "rating_cache": Decimal("4.65"),
        "reviews_count_cache": 18,
        "description": "سيروم خفيف بـ 6 زيوت زهرية نادرة يغذي الشعر دون إثقاله.",
        "offers": [
            {"store": "golden-scent", "price": Decimal("85.00"), "original": Decimal("115.00"), "url": "https://www.goldenscent.com/loreal-extraordinary-oil-serum"},
        ],
    },
    # --- Supplements ---
    {
        "category": "vitamins",
        "brand": "iherb",
        "name": "فيتامين سي 1000 مجم مع الزنك — 60 كبسولة نباتية",
        "name_en": "Vitamin C 1000mg with Zinc 60 Capsules",
        "slug": "vitamin-c-1000mg-zinc-60caps",
        "image": "/assets/beauty/products/vitamins.svg",
        "price": Decimal("79.00"),
        "compare_at_price": Decimal("95.00"),
        "attributes": {"الكمية": "60 كبسولة", "التركيز": "1000 مجم", "الفائدة": "دعم المناعة والكولاجين"},
        "is_featured": True,
        "is_best_seller": False,
        "rating_cache": Decimal("4.85"),
        "reviews_count_cache": 42,
        "description": "مكمل فيتامين C مع الزنك لدعم المناعة ونضارة البشرة وحماية الخلايا.",
        "offers": [
            {"store": "iherb", "price": Decimal("68.00"), "original": Decimal("95.00"), "coupon": "IHERB10", "coupon_desc": "خصم 10% على المكملات", "url": "https://www.iherb.com/pr/vitamin-c-1000mg-with-zinc"},
        ],
    },
    {
        "category": "vitamins",
        "brand": "iherb",
        "name": "فيتامين د3 5000 وحدة دولية مع K2 — 60 كبسولة",
        "name_en": "Vitamin D3 5000 IU + K2 60 Capsules",
        "slug": "vitamin-d3-5000iu-k2-60caps",
        "image": "/assets/beauty/products/vitamins.svg",
        "price": Decimal("95.00"),
        "compare_at_price": Decimal("110.00"),
        "attributes": {"الكمية": "60 كبسولة", "الجرعة": "5000 IU", "المكونات": "فيتامين D3 + K2"},
        "is_featured": False,
        "is_best_seller": False,
        "rating_cache": Decimal("4.90"),
        "reviews_count_cache": 33,
        "description": "تركيبة متكاملة لامتصاص الكالسيوم ودعم صحة العظام والطاقة اليومية.",
        "offers": [
            {"store": "iherb", "price": Decimal("84.00"), "original": Decimal("110.00"), "url": "https://www.iherb.com/pr/vitamin-d3-k2-5000iu"},
        ],
    },
    {
        "category": "protein",
        "brand": "myprotein",
        "name": "ماي بروتين إيمباكت واي بروتين بنكهة الشوكولاتة 1 كجم",
        "name_en": "Myprotein Impact Whey Protein Chocolate 1kg",
        "slug": "myprotein-impact-whey-chocolate-1kg",
        "image": "/assets/beauty/products/protein.svg",
        "price": Decimal("199.00"),
        "compare_at_price": Decimal("245.00"),
        "attributes": {"الوزن": "1 كجم", "النكهة": "شوكولاتة ناعمة", "البروتين/الحصة": "21 جم"},
        "is_featured": False,
        "is_best_seller": True,
        "rating_cache": Decimal("4.80"),
        "reviews_count_cache": 27,
        "description": "بروتين مصل اللبن عالي النقاء سريع الامتصاص لدعم الكتلة العضلية والاستشفاء.",
        "offers": [
            {"store": "iherb", "price": Decimal("185.00"), "original": Decimal("245.00"), "url": "https://www.iherb.com/pr/myprotein-impact-whey-chocolate"},
        ],
    },
    {
        "category": "weight-management",
        "brand": "iherb",
        "name": "خلاصة الشاي الأخضر والـ EGCG لإدارة الوزن — 90 كبسولة",
        "name_en": "Green Tea Extract Slimming Capsules 90 Caps",
        "slug": "green-tea-extract-slimming-90caps",
        "image": "/assets/beauty/products/slimming.svg",
        "price": Decimal("69.00"),
        "compare_at_price": Decimal("85.00"),
        "attributes": {"الكمية": "90 كبسولة", "المكونات": "خلاصة شاي أخضر + مضادات أكسدة"},
        "is_featured": False,
        "is_best_seller": False,
        "rating_cache": Decimal("4.55"),
        "reviews_count_cache": 14,
        "description": "مكمل طبيعي لدعم معدل الأيض والنشاط اليومي بمضادات أكسدة مركزة.",
        "offers": [
            {"store": "iherb", "price": Decimal("62.00"), "original": Decimal("85.00"), "url": "https://www.iherb.com/pr/green-tea-extract-slimming"},
        ],
    },
    # --- Fashion ---
    {
        "category": "women-fashion",
        "brand": "namshi",
        "name": "فستان سهرة حريري أنيق باللون الخمري",
        "name_en": "Silky Evening Dress in Burgundy",
        "slug": "namshi-silky-evening-dress-burgundy",
        "image": "/assets/beauty/products/dress.svg",
        "price": Decimal("349.00"),
        "compare_at_price": Decimal("449.00"),
        "attributes": {"المقاس": "S, M, L, XL", "اللون": "خمري", "الخامة": "ساتان حريري"},
        "is_featured": False,
        "is_best_seller": False,
        "rating_cache": Decimal("4.75"),
        "reviews_count_cache": 16,
        "description": "فستان سهرة انسيابي بتفصيل ناعم ولون عنابي فاخر مناسب للمناسبات.",
        "offers": [
            {"store": "namshi", "price": Decimal("329.00"), "original": Decimal("449.00"), "coupon": "STYLE20", "coupon_desc": "خصم 20% على الأزياء", "url": "https://www.namshi.com/silky-evening-dress-burgundy"},
        ],
    },
    {
        "category": "modest-wear",
        "brand": "namshi",
        "name": "عباءة رسمية فاخرة بياقة مطرزة بالذهبي — أسود",
        "name_en": "Formal Abaya with Embroidered Collar - Black",
        "slug": "namshi-formal-abaya-embroidered-black",
        "image": "/assets/beauty/products/abaya.svg",
        "price": Decimal("289.00"),
        "compare_at_price": Decimal("359.00"),
        "attributes": {"المقاس": "54, 56, 58, 60", "اللون": "أسود ملكي", "التطريز": "خيوط ذهبية"},
        "is_featured": True,
        "is_best_seller": False,
        "rating_cache": Decimal("4.88"),
        "reviews_count_cache": 31,
        "description": "عباءة كريب راقية مع طرحة متناسقة وتطريز ذهبي هادئ للمناسبات والعمل.",
        "offers": [
            {"store": "namshi", "price": Decimal("269.00"), "original": Decimal("359.00"), "url": "https://www.namshi.com/formal-abaya-embroidered"},
        ],
    },
    {
        "category": "men-fashion",
        "brand": "namshi",
        "name": "قميص بولو قطني كلاسيكي بلون الكريم",
        "name_en": "Cotton Polo Shirt in Cream",
        "slug": "namshi-cotton-polo-cream",
        "image": "/assets/beauty/products/polo.svg",
        "price": Decimal("149.00"),
        "compare_at_price": Decimal("179.00"),
        "attributes": {"المقاس": "S, M, L, XL, XXL", "اللون": "عاجي كريمي", "الخامة": "قطن 100%"},
        "is_featured": False,
        "is_best_seller": False,
        "rating_cache": Decimal("4.60"),
        "reviews_count_cache": 12,
        "description": "قميص بولو رجالي بخامة قطنية مسامية مريحة لإطلالة يومية أنيقة.",
        "offers": [
            {"store": "namshi", "price": Decimal("135.00"), "original": Decimal("179.00"), "url": "https://www.namshi.com/cotton-polo-cream"},
        ],
    },
    # --- Accessories ---
    {
        "category": "bags",
        "brand": "namshi",
        "name": "حقيبة يد جلدية أنيقة بلون الكاميل",
        "name_en": "Leather Handbag in Camel",
        "slug": "namshi-leather-handbag-camel",
        "image": "/assets/beauty/products/handbag.svg",
        "price": Decimal("499.00"),
        "compare_at_price": Decimal("649.00"),
        "attributes": {"اللون": "كاميل دافئ", "الخامة": "جلد فاخر", "الأبعاد": "30×20×12 سم"},
        "is_featured": False,
        "is_best_seller": True,
        "rating_cache": Decimal("4.85"),
        "reviews_count_cache": 21,
        "description": "حقيبة يد عصرية بمقبض متين وقفل ذهبي مطفأ تناسب الإطلالات النهارية والمسائية.",
        "offers": [
            {"store": "namshi", "price": Decimal("469.00"), "original": Decimal("649.00"), "url": "https://www.namshi.com/leather-handbag-camel"},
        ],
    },
    {
        "category": "jewelry",
        "brand": "namshi",
        "name": "طقم مجوهرات مطلي بالذهب عيار 18 — عقد وسوار",
        "name_en": "Gold Stainless Steel Jewelry Set",
        "slug": "namshi-gold-stainless-steel-jewelry-set",
        "image": "/assets/beauty/products/jewelry.svg",
        "price": Decimal("189.00"),
        "compare_at_price": Decimal("239.00"),
        "attributes": {"الخامة": "ستانلس ستيل مطلي ذهب", "يشمل": "عقد + سوار + خاتم"},
        "is_featured": False,
        "is_best_seller": False,
        "rating_cache": Decimal("4.70"),
        "reviews_count_cache": 11,
        "description": "طقم مجوهرات ناعم مقاوم للصدأ والبهتان بتصميم عصري فاخر.",
        "offers": [
            {"store": "namshi", "price": Decimal("169.00"), "original": Decimal("239.00"), "url": "https://www.namshi.com/gold-stainless-jewelry-set"},
        ],
    },
    # --- Baby & Kids ---
    {
        "category": "baby-care",
        "brand": "cetaphil",
        "name": "سيتافيل بيبي غسول وشامبو لطيف للأطفال 230 مل",
        "name_en": "Cetaphil Baby Gentle Wash & Shampoo 230ml",
        "slug": "cetaphil-baby-gentle-wash-230ml",
        "image": "/assets/beauty/products/baby-wash.svg",
        "price": Decimal("69.00"),
        "compare_at_price": Decimal("82.00"),
        "attributes": {"الحجم": "230 مل", "نوع البشرة": "بشرة الأطفال الحساسة", "خالٍ من": "البارابين والدموع"},
        "is_featured": False,
        "is_best_seller": True,
        "rating_cache": Decimal("4.95"),
        "reviews_count_cache": 38,
        "description": "غسول لطيف بالبابونج والبانثينول لتنظيف بشرة وشعر الطفل يومياً بأمان.",
        "offers": [
            {"store": "iherb", "price": Decimal("59.00"), "original": Decimal("82.00"), "url": "https://www.iherb.com/pr/cetaphil-baby-gentle-wash"},
        ],
    },
]

BEAUTY_HERO_BANNERS: list[dict] = [
    {
        "title": "عروض العناية بالبشرة الفاخرة",
        "subtitle": "قارني أسعار السيروم والواقيات من سيفورا وآي هيرب وغولدن سنت",
        "image_desktop": "/assets/beauty/banners/hero-skincare.svg",
        "link_url": "/category/skincare",
        "badge_text": "إشراقة البشرة",
        "sort_order": 1,
    },
    {
        "title": "عالم العطور والعود الملكي",
        "subtitle": "أفخم العطور العالمية والبخور الخليجي بأفضل العروض",
        "image_desktop": "/assets/beauty/banners/hero-perfumes.svg",
        "link_url": "/category/perfumes",
        "badge_text": "عطور مختارة",
        "sort_order": 2,
    },
    {
        "title": "الأزياء والحقائب والإكسسوارات",
        "subtitle": "عبايات، فساتين سهرة وحقائب جلدية عبر الشركاء",
        "image_desktop": "/assets/beauty/banners/hero-fashion.svg",
        "link_url": "/category/fashion",
        "badge_text": "إطلالات الموسم",
        "sort_order": 3,
    },
]

BEAUTY_PROMO_BANNERS: list[dict] = [
    {"title": "سيروم ومرطبات البشرة", "image": "/assets/beauty/banners/promo-skincare.svg", "link_url": "/category/skincare", "position": PromoBanner.Position.HOME_TOP, "sort_order": 1},
    {"title": "مكياج الوجه والشفاه", "image": "/assets/beauty/banners/promo-makeup.svg", "link_url": "/category/makeup", "position": PromoBanner.Position.HOME_TOP, "sort_order": 2},
    {"title": "عطور فرنسية وعود", "image": "/assets/beauty/banners/promo-perfumes.svg", "link_url": "/category/perfumes", "position": PromoBanner.Position.HOME_TOP, "sort_order": 3},
    {"title": "فيتامينات ومكملات", "image": "/assets/beauty/banners/promo-supplements.svg", "link_url": "/category/supplements", "position": PromoBanner.Position.HOME_TOP, "sort_order": 4},
    {"title": "عبايات وأزياء وإطلالات مسائية", "image": "/assets/beauty/banners/promo-fashion-wide.svg", "link_url": "/category/fashion", "position": PromoBanner.Position.HOME_MIDDLE, "sort_order": 1},
    {"title": "عروض البخور والعطور الخليجية", "image": "/assets/beauty/banners/promo-oud-wide.svg", "link_url": "/category/oud-incense", "position": PromoBanner.Position.HOME_MIDDLE, "sort_order": 2},
]


def seed_base_taxonomy() -> dict[str, Category]:
    """Ensure base storefront categories and default StoreSettings exist without seeding demo offers."""
    cat_map: dict[str, Category] = {}
    for root_data in BEAUTY_CATEGORIES:
        children = root_data.get("children", [])
        root_defaults = {k: v for k, v in root_data.items() if k != "children"}
        root, _ = Category.objects.update_or_create(
            slug=root_data["slug"],
            defaults={
                **root_defaults,
                "is_active": True,
                "is_featured": True,
                "parent": None,
            },
        )
        cat_map[root.slug] = root
        for child_data in children:
            child, _ = Category.objects.update_or_create(
                slug=child_data["slug"],
                defaults={
                    **child_data,
                    "is_active": True,
                    "is_featured": False,
                    "parent": root,
                },
            )
            cat_map[child.slug] = child

    settings = StoreSettings.get_solo()
    settings.store_name = settings.store_name or "رَوْنَق"
    settings.tagline = settings.tagline or "رونقكِ بأفضل سعر"
    settings.primary_color = settings.primary_color or "#181818"
    settings.secondary_color = settings.secondary_color or "#9E1F63"
    settings.accent_color = settings.accent_color or "#D81B60"
    settings.currency = settings.currency or "SAR"
    settings.save()
    cache.delete(CACHE_KEY_CATEGORY_TREE)
    cache.delete(CACHE_KEY_STORE_SETTINGS)
    return cat_map


@transaction.atomic
def purge_demo_catalog() -> dict[str, int]:
    """Remove only seeded demo products, offers, stores, brands, banners, and collections."""
    demo_store_slugs = {s["slug"] for s in AFFILIATE_STORES}
    demo_product_slugs = {p["slug"] for p in BEAUTY_PRODUCTS}
    demo_brand_slugs = {b["slug"] for b in BEAUTY_BRANDS}
    demo_hero_titles = {h["title"] for h in BEAUTY_HERO_BANNERS}
    demo_promo_titles = {b["title"] for b in BEAUTY_PROMO_BANNERS}

    demo_offers_qs = ProductOffer.objects.filter(
        product__slug__in=demo_product_slugs
    ) | ProductOffer.objects.filter(store__slug__in=demo_store_slugs)
    demo_offer_ids = list(demo_offers_qs.values_list("id", flat=True).distinct())

    clicks_deleted, _ = ClickLog.objects.filter(offer_id__in=demo_offer_ids).delete()
    offers_deleted, _ = ProductOffer.objects.filter(id__in=demo_offer_ids).delete()

    demo_feeds_qs = FeedSource.objects.filter(store__slug__in=demo_store_slugs)
    runs_deleted, _ = FeedSyncRun.objects.filter(source__in=demo_feeds_qs).delete()
    feeds_deleted, _ = demo_feeds_qs.delete()

    products_deleted, _ = Product.objects.filter(slug__in=demo_product_slugs).delete()
    stores_deleted, _ = AffiliateStore.objects.filter(slug__in=demo_store_slugs).delete()
    brands_deleted, _ = Brand.objects.filter(slug__in=demo_brand_slugs).delete()
    hero_deleted, _ = HeroBanner.objects.filter(title__in=demo_hero_titles).delete()
    promo_deleted, _ = PromoBanner.objects.filter(title__in=demo_promo_titles).delete()
    collections_deleted, _ = Collection.objects.filter(slug__in={"weekly-deals", "best-sellers"}).delete()

    cache.delete(CACHE_KEY_CATEGORY_TREE)
    cache.delete(CACHE_KEY_STORE_SETTINGS)
    return {
        "clicks": clicks_deleted,
        "offers": offers_deleted,
        "runs": runs_deleted,
        "feeds": feeds_deleted,
        "products": products_deleted,
        "stores": stores_deleted,
        "brands": brands_deleted,
        "hero_banners": hero_deleted,
        "promo_banners": promo_deleted,
        "collections": collections_deleted,
    }


class Command(BaseCommand):
    help = "Seed the Rawnaq Beauty catalog: categories, brands, affiliate stores, products, offers, and banners."

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear-old",
            action="store_true",
            default=False,
            help="Deactivate all non-beauty legacy categories, brands, products, collections, and banners.",
        )

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        if options["clear_old"]:
            self._deactivate_legacy()

        cats = self._seed_categories()
        self.stdout.write(self.style.SUCCESS(f"✔ Categories: {len(cats)} created/updated"))

        brands = self._seed_brands()
        self.stdout.write(self.style.SUCCESS(f"✔ Brands: {len(brands)} created/updated"))

        stores = self._seed_affiliate_stores()
        self.stdout.write(self.style.SUCCESS(f"✔ Affiliate stores: {len(stores)} created/updated"))

        prods, offers = self._seed_products(cats, brands, stores)
        self.stdout.write(self.style.SUCCESS(f"✔ Products: {prods} | Offers: {offers}"))

        hero_cnt, promo_cnt = self._seed_banners()
        self.stdout.write(self.style.SUCCESS(f"✔ Banners: {hero_cnt} hero | {promo_cnt} promo"))

        self._update_store_settings()
        cache.delete(CACHE_KEY_CATEGORY_TREE)
        cache.delete(CACHE_KEY_STORE_SETTINGS)
        self.stdout.write(self.style.SUCCESS("🎉 Beauty catalog seeded successfully!"))

    def _deactivate_legacy(self) -> None:
        """Deactivate all legacy tech/books categories, brands, products, collections, and banners."""
        beauty_cat_slugs = {c["slug"] for c in BEAUTY_CATEGORIES}
        for c in BEAUTY_CATEGORIES:
            beauty_cat_slugs.update(child["slug"] for child in c.get("children", []))
        beauty_brand_slugs = {b["slug"] for b in BEAUTY_BRANDS}
        beauty_product_slugs = {p["slug"] for p in BEAUTY_PRODUCTS}
        beauty_hero_titles = {h["title"] for h in BEAUTY_HERO_BANNERS}
        beauty_promo_titles = {p["title"] for p in BEAUTY_PROMO_BANNERS}

        Product.objects.exclude(slug__in=beauty_product_slugs).update(is_active=False, is_featured=False, is_best_seller=False)
        Category.objects.exclude(slug__in=beauty_cat_slugs).update(is_active=False, is_featured=False)
        Brand.objects.exclude(slug__in=beauty_brand_slugs).update(is_active=False, is_featured=False)
        Collection.objects.exclude(slug__in={"weekly-deals", "best-sellers"}).update(is_active=False)
        HeroBanner.objects.exclude(title__in=beauty_hero_titles).update(is_active=False)
        PromoBanner.objects.exclude(title__in=beauty_promo_titles).update(is_active=False)
        self.stdout.write("  Legacy tech/books catalog & banners deactivated.")

    def _seed_categories(self) -> dict[str, Category]:
        return seed_base_taxonomy()

    def _seed_brands(self) -> dict[str, Brand]:
        brand_map: dict[str, Brand] = {}
        for b in BEAUTY_BRANDS:
            brand, _ = Brand.objects.update_or_create(
                slug=b["slug"],
                defaults={
                    "name": b["name"],
                    "name_en": b["name_en"],
                    "logo": b["logo"],
                    "is_featured": b["is_featured"],
                    "is_active": True,
                    "sort_order": b["sort_order"],
                },
            )
            brand_map[brand.slug] = brand
        return brand_map

    def _seed_affiliate_stores(self) -> dict[str, AffiliateStore]:
        store_map: dict[str, AffiliateStore] = {}
        for s in AFFILIATE_STORES:
            store, _ = AffiliateStore.objects.update_or_create(
                slug=s["slug"],
                defaults={
                    "name": s["name"],
                    "merchant_key": s["merchant_key"],
                    "network": s["network"],
                    "website_url": s["website_url"],
                    "allowed_domains": s["allowed_domains"],
                    "price_freshness_hours": s["price_freshness_hours"],
                    "is_active": True,
                },
            )
            store_map[store.slug] = store
        return store_map

    def _seed_products(
        self,
        cats: dict[str, Category],
        brands: dict[str, Brand],
        stores: dict[str, AffiliateStore],
    ) -> tuple[int, int]:
        prod_count = 0
        offer_count = 0
        now = timezone.now()

        for p in BEAUTY_PRODUCTS:
            cat = cats.get(p["category"])
            brand = brands.get(p["brand"])
            if not cat:
                continue

            attrs = dict(p.get("attributes", {}))
            if p.get("image"):
                attrs["_primary_image"] = p["image"]

            product, _ = Product.objects.update_or_create(
                slug=p["slug"],
                defaults={
                    "name": p["name"],
                    "name_en": p["name_en"],
                    "category": cat,
                    "brand": brand,
                    "price": p["price"],
                    "compare_at_price": p.get("compare_at_price"),
                    "attributes": attrs,
                    "is_active": True,
                    "is_featured": p.get("is_featured", False),
                    "is_best_seller": p.get("is_best_seller", False),
                    "rating_cache": p.get("rating_cache", Decimal("4.80")),
                    "reviews_count_cache": p.get("reviews_count_cache", 10),
                    "stock_quantity": p.get("stock_quantity", 50),
                    "description": p.get("description", ""),
                    "warranty_info": "",
                },
            )
            prod_count += 1

            for o in p.get("offers", []):
                store = stores.get(o["store"])
                if not store:
                    continue
                offer = ProductOffer.objects.filter(
                    product=product,
                    store=store,
                    variant__isnull=True,
                ).first()
                if offer is None:
                    offer = ProductOffer(product=product, store=store, variant=None)
                offer.price_sar = o["price"]
                offer.original_price_sar = o.get("original")
                offer.coupon_code = o.get("coupon", "")
                offer.coupon_description = o.get("coupon_desc", "")
                offer.affiliate_url = o["url"]
                offer.in_stock = True
                offer.is_active = True
                offer.last_synced_at = now
                offer.full_clean()
                offer.save()
                offer_count += 1

        return prod_count, offer_count

    def _seed_banners(self) -> tuple[int, int]:
        hero_cnt = 0
        for h in BEAUTY_HERO_BANNERS:
            HeroBanner.objects.update_or_create(
                title=h["title"],
                defaults={
                    "subtitle": h["subtitle"],
                    "image_desktop": h["image_desktop"],
                    "image_mobile": h["image_desktop"],
                    "link_url": h["link_url"],
                    "badge_text": h["badge_text"],
                    "sort_order": h["sort_order"],
                    "is_active": True,
                },
            )
            hero_cnt += 1

        promo_cnt = 0
        for b in BEAUTY_PROMO_BANNERS:
            PromoBanner.objects.update_or_create(
                title=b["title"],
                defaults={
                    "image": b["image"],
                    "link_url": b["link_url"],
                    "position": b["position"],
                    "sort_order": b["sort_order"],
                    "is_active": True,
                },
            )
            promo_cnt += 1

        return hero_cnt, promo_cnt

    def _update_store_settings(self) -> None:
        settings = StoreSettings.get_solo()
        settings.store_name = "رَوْنَق"
        settings.tagline = "رونقكِ بأفضل سعر"
        settings.primary_color = "#181818"
        settings.secondary_color = "#9E1F63"
        settings.accent_color = "#D81B60"
        settings.currency = "SAR"
        settings.operating_country = StoreSettings.OperatingCountry.ALL
        settings.save()
