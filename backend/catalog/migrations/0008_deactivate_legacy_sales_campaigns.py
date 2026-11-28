from django.db import migrations


LEGACY_HERO_TITLES = [
    "أجهزة MacBook Pro 14 بمعالج M6 متوفرة الآن",
    "سامسونج Galaxy S26 Ultra بعروض لفترة محدودة",
    "اشترِ كتابين واحصل على الثالث مجاناً",
    "أجهزة iPad mini الجديدة بخفة وأداء مذهل",
]

LEGACY_PROMO_TITLES = [
    "Infinix Note 60 Pro 256GB عرض خاص",
    "مكبر صوت محمول من AJS بعرض التوفير",
    "مكنسة Xiaomi RoboVac S40 الذكية",
    "حزمة PlayStation 5 Slim مع Marvel Wolverine",
    "تلفزيون LG الذكي 65 بوصة بتقنية 4K Mini RGB",
    "ساعات Apple Watch Series 11 بأفضل الأسعار",
    "أجهزة التابلت من Samsung بخصومات حتى 34%",
    "أجهزة اللابتوب من Asus بخصم حتى 40%",
    "إكسسوارات الألعاب الاحترافية من Sony",
]


def deactivate_legacy_sales_campaigns(apps, schema_editor):
    HeroBanner = apps.get_model("core", "HeroBanner")
    PromoBanner = apps.get_model("core", "PromoBanner")
    HeroBanner.objects.filter(title__in=LEGACY_HERO_TITLES).update(is_active=False)
    PromoBanner.objects.filter(title__in=LEGACY_PROMO_TITLES).update(is_active=False)


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0007_remove_direct_sale_banners"),
        ("core", "0013_affiliate_only_store_mode"),
    ]

    operations = [
        migrations.RunPython(deactivate_legacy_sales_campaigns, migrations.RunPython.noop),
    ]
