from django.apps import AppConfig


class SeoConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "seo"
    verbose_name = "إدارة وتحليل SEO"

    def ready(self) -> None:
        import seo.signals  # noqa: F401
