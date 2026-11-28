from django.db import migrations, models


def enforce_affiliate_only(apps, schema_editor):
    StoreSettings = apps.get_model("core", "StoreSettings")
    StoreSettings.objects.update(
        direct_sales_enabled=False,
        affiliate_mode_enabled=True,
    )


class Migration(migrations.Migration):
    dependencies = [("core", "0012_store_sales_mode_flags")]

    operations = [
        migrations.AlterField(
            model_name="storesettings",
            name="direct_sales_enabled",
            field=models.BooleanField(default=False, verbose_name="تفعيل البيع المباشر"),
        ),
        migrations.AlterField(
            model_name="storesettings",
            name="affiliate_mode_enabled",
            field=models.BooleanField(default=True, verbose_name="تفعيل وضع التسويق بالعمولة"),
        ),
        migrations.RunPython(enforce_affiliate_only, migrations.RunPython.noop),
    ]
