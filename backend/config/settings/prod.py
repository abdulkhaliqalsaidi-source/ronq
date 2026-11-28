"""
Production settings for رَوْنَق للجمال (Rawnaq Beauty) platform.
Enforces strict HTTPS, secure cookies, HSTS, optional Redis caching, and CSRF protection.
"""
import os
from decouple import config, Csv
from .base import *  # noqa: F401, F403

DEBUG = False
ALLOW_MOCK_INTEGRATIONS = False

# Serve static files via WhiteNoise when installed
try:
    import whitenoise  # noqa: F401
except ImportError:
    pass
else:
    MIDDLEWARE = [
        MIDDLEWARE[0],  # noqa: F405
        "whitenoise.middleware.WhiteNoiseMiddleware",
        *MIDDLEWARE[1:],  # noqa: F405
    ]
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
    }

# Optional Redis caching in production (falls back safely to in-memory cache on single-node free tiers)
REDIS_URL = config("REDIS_URL", default="").strip()
if REDIS_URL:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    }

# Strict host and origin validation from environment + PaaS hostnames
_platform_hosts = [
    h.strip()
    for h in (
        os.environ.get("RENDER_EXTERNAL_HOSTNAME", ""),
        os.environ.get("RENDER_SERVICE_NAME", ""),
        os.environ.get("KOYEB_PUBLIC_DOMAIN", ""),
        os.environ.get("RAILWAY_PUBLIC_DOMAIN", ""),
    )
    if h and h.strip()
]
_frontend_url = config("FRONTEND_URL", default="").strip().rstrip("/")
_public_site_url = config("PUBLIC_SITE_URL", default="").strip().rstrip("/")
_is_render = bool(os.environ.get("RENDER", "").strip())

ALLOWED_HOSTS = list(
    dict.fromkeys([
        *config("ALLOWED_HOSTS", default="rawnaq.sa,www.rawnaq.sa,api.rawnaq.sa,localhost,127.0.0.1", cast=Csv()),
        *_platform_hosts,
        *( [".onrender.com"] if _is_render else [] ),
    ])
)
CORS_ALLOWED_ORIGINS = list(
    dict.fromkeys([
        *config("CORS_ALLOWED_ORIGINS", default="https://rawnaq.sa", cast=Csv()),
        *([_frontend_url] if _frontend_url else []),
        *([_public_site_url] if _public_site_url else []),
    ])
)
CSRF_TRUSTED_ORIGINS = list(
    dict.fromkeys([
        *config("CSRF_TRUSTED_ORIGINS", default="https://rawnaq.sa,https://api.rawnaq.sa", cast=Csv()),
        *[f"https://{h}" for h in _platform_hosts],
        *( ["https://*.onrender.com"] if _is_render else [] ),
        *([_frontend_url] if _frontend_url else []),
        *([_public_site_url] if _public_site_url else []),
    ])
)
CORS_ALLOW_ALL_ORIGINS = False

# HTTPS & Proxy Security
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = config("SECURE_SSL_REDIRECT", default=(not _is_render), cast=bool)
SECURE_REDIRECT_EXEMPT = [r"^api/v1/health/"]

# Cookies Security (HTTPS only)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

# HTTP Strict Transport Security (HSTS)
SECURE_HSTS_SECONDS = config("SECURE_HSTS_SECONDS", default=31536000, cast=int)  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Browser Protection Headers
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = "DENY"

# Email backend for production
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = config("EMAIL_HOST", default="")
EMAIL_PORT = config("EMAIL_PORT", default=587, cast=int)
EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = config("EMAIL_USE_TLS", default=True, cast=bool)
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="") or EMAIL_HOST_USER or "noreply@rawnaq.sa"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {"format": "[{asctime}] {levelname} {name}: {message}", "style": "{"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "verbose"},
    },
    "root": {"handlers": ["console"], "level": config("LOG_LEVEL", default="INFO")},
}
