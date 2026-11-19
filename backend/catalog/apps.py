from django.apps import AppConfig


class CatalogConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "catalog"
    verbose_name = "الكتالوج"

    def ready(self):
        import catalog.signals  # noqa: F401 — register image conversion signals
