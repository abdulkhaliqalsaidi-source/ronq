import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="NotificationTemplate",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(db_index=True, max_length=50, unique=True, verbose_name="رمز القالب")),
                ("name", models.CharField(max_length=100, verbose_name="اسم القالب")),
                ("channel", models.CharField(choices=[("email", "بريد إلكتروني"), ("sms", "رسالة نصية SMS"), ("whatsapp", "واتساب"), ("push", "إشعار ويب/تطبيق")], default="email", max_length=20, verbose_name="القناة الافتراضية")),
                ("subject_template", models.CharField(blank=True, max_length=255, verbose_name="قالب الموضوع")),
                ("body_template", models.TextField(verbose_name="قالب النص")),
                ("is_active", models.BooleanField(default=True, verbose_name="مفعل")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الإنشاء")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="تاريخ التحديث")),
            ],
            options={
                "verbose_name": "قالب إشعار",
                "verbose_name_plural": "قوالب الإشعارات",
                "ordering": ["code"],
            },
        ),
        migrations.CreateModel(
            name="NotificationLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("recipient", models.CharField(db_index=True, max_length=120, verbose_name="المستلم")),
                ("channel", models.CharField(choices=[("email", "بريد إلكتروني"), ("sms", "رسالة نصية SMS"), ("whatsapp", "واتساب"), ("push", "إشعار ويب/تطبيق")], max_length=20, verbose_name="القناة")),
                ("subject", models.CharField(blank=True, max_length=255, verbose_name="الموضوع")),
                ("content", models.TextField(verbose_name="محتوى الرسالة")),
                ("status", models.CharField(choices=[("pending", "قيد الإرسال"), ("sent", "تم الإرسال"), ("failed", "فشل الإرسال")], db_index=True, default="pending", max_length=20, verbose_name="الحالة")),
                ("error_message", models.TextField(blank=True, verbose_name="رسالة الخطأ")),
                ("metadata", models.JSONField(blank=True, default=dict, verbose_name="بيانات إضافية")),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="تاريخ الإنشاء")),
                ("sent_at", models.DateTimeField(blank=True, null=True, verbose_name="تاريخ الإرسال")),
                (
                    "template",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="logs",
                        to="notifications.notificationtemplate",
                        verbose_name="القالب المستخدم",
                    ),
                ),
            ],
            options={
                "verbose_name": "سجل إشعار",
                "verbose_name_plural": "سجل الإشعارات",
                "ordering": ["-created_at"],
            },
        ),
    ]
