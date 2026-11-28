from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0011_delete_storebranch")]

    operations = [
        migrations.AddField(
            model_name="storesettings",
            name="direct_sales_enabled",
            field=models.BooleanField(default=True, verbose_name="تفعيل البيع المباشر"),
        ),
        migrations.AddField(
            model_name="storesettings",
            name="affiliate_mode_enabled",
            field=models.BooleanField(default=False, verbose_name="تفعيل وضع التسويق بالعمولة"),
        ),
        migrations.AddField(
            model_name="storesettings",
            name="sales_mode_changed_at",
            field=models.DateTimeField(blank=True, editable=False, null=True, verbose_name="آخر تغيير لنمط البيع"),
        ),
    ]
