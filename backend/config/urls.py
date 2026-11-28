from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
from core.views import ServiceRootView
from affiliate.views import AffiliateRedirectView
from seo.public_views import PublicSeoHtmlView, RobotsTxtView, SitemapIndexView, SitemapSectionView
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    path("", ServiceRootView.as_view(), name="service-root"),
    path("robots.txt", RobotsTxtView.as_view(), name="robots-txt"),
    path("sitemap.xml", SitemapIndexView.as_view(), name="sitemap-index"),
    path("sitemaps/<str:section>.xml", SitemapSectionView.as_view(), name="sitemap-section"),
    path("seo/ssr/", PublicSeoHtmlView.as_view(), {"route_path": ""}, name="seo-ssr-home"),
    re_path(r"^seo/ssr/(?P<route_path>.*)$", PublicSeoHtmlView.as_view(), name="seo-ssr-route"),
    path("go/<str:offer_id>", AffiliateRedirectView.as_view(), name="affiliate-redirect"),
    path(settings.ADMIN_URL, admin.site.urls),
    # OpenAPI 3.0 Documentation
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # API endpoints
    path("api/v1/", include("config.api_urls")),
]

# Serve media files in development or when PaaS deployment enables SERVE_MEDIA=True
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
elif getattr(settings, "SERVE_MEDIA", False):
    urlpatterns += [
        re_path(
            r"^media/(?!receipts/)(?P<path>.*)$",
            serve,
            {"document_root": settings.MEDIA_ROOT},
        ),
    ]
