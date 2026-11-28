from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("core", "0013_affiliate_only_store_mode")]

    operations = [
        migrations.RemoveField(model_name="storesettings", name="return_policy"),
        migrations.RemoveField(model_name="storesettings", name="enable_delivery"),
        migrations.RemoveField(model_name="storesettings", name="enable_wallet_payment"),
        migrations.RemoveField(model_name="storesettings", name="direct_sales_enabled"),
        migrations.RemoveField(model_name="storesettings", name="affiliate_mode_enabled"),
        migrations.RemoveField(model_name="storesettings", name="sales_mode_changed_at"),
    ]
