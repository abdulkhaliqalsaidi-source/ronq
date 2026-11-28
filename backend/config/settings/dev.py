"""Development settings — extends base."""
from .base import *  # noqa: F401, F403

DEBUG = True
ALLOW_MOCK_INTEGRATIONS = True
ALLOWED_HOSTS = ["*"]

# Allow all origins in dev
CORS_ALLOW_ALL_ORIGINS = True

# django-extensions for shell_plus, etc. (if installed)
try:
    import django_extensions  # noqa: F401
    INSTALLED_APPS += ["django_extensions"]  # noqa: F405
except ImportError:
    pass

# Simpler password for dev
AUTH_PASSWORD_VALIDATORS = []

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
