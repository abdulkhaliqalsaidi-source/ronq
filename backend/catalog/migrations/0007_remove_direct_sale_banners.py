from django.db import migrations


DIRECT_SALE_PATHS = {
    "/cart",
    "/checkout",
    "/business",
    "/trade-in",
    "/returns",
    "/warranty",
    "/warranty-repair",
    "/installments",
}


def remove_direct_sale_banners(apps, schema_editor):
    for model_name in ("HeroBanner", "PromoBanner"):
        model = apps.get_model("core", model_name)
        for banner in model.objects.all().only("pk", "link_url").iterator():
            path = (banner.link_url or "").split("?", 1)[0].rstrip("/")
            if path in DIRECT_SALE_PATHS or any(path.startswith(f"{item}/") for item in DIRECT_SALE_PATHS):
                banner.delete()


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0006_affiliate_catalog_price_default"),
        ("core", "0013_affiliate_only_store_mode"),
    ]

    operations = [
        migrations.RunPython(remove_direct_sale_banners, migrations.RunPython.noop),
    ]
