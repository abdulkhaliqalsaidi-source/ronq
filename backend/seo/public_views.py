from __future__ import annotations

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.views import View
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import filters, generics, status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from seo.metadata_builder import resolve_page_seo_context
from seo.models import BlogArticle, SeoSettings
from seo.selectors import list_blog_articles
from seo.serializers import BlogArticleSerializer, PublicBlogArticleListSerializer
from seo.sitemaps import build_robots_txt, build_section_sitemap_xml, build_sitemap_index_xml
from seo.ssr_renderer import render_public_ssr_html


def _resolve_base_url_override(request) -> str | None:
    cfg = SeoSettings.get_solo()
    if (cfg.public_base_url or "").strip():
        return None
    host = request.get_host()
    if not host:
        return None
    hostname = host.split(":")[0].lower()
    if hostname in {"backend", "nuxt", "testserver", "localhost", "127.0.0.1"}:
        return None
    return f"{request.scheme}://{host}"


class RobotsTxtView(View):
    """Serve dynamic /robots.txt."""

    def get(self, request):
        content = build_robots_txt(base_url_override=_resolve_base_url_override(request))
        return HttpResponse(content, content_type="text/plain; charset=utf-8")


class SitemapIndexView(View):
    """Serve dynamic /sitemap.xml."""

    def get(self, request):
        cfg = SeoSettings.get_solo()
        if not cfg.sitemap_enabled:
            return HttpResponse("Sitemap is disabled.", status=404, content_type="text/plain; charset=utf-8")
        xml_content = build_sitemap_index_xml(base_url_override=_resolve_base_url_override(request))
        return HttpResponse(xml_content, content_type="application/xml; charset=utf-8")


class SitemapSectionView(View):
    """Serve dynamic /sitemaps/<section>.xml."""

    VALID_SECTIONS = {"pages", "categories", "brands", "products", "articles"}

    def get(self, request, section: str):
        cfg = SeoSettings.get_solo()
        if not cfg.sitemap_enabled or section not in self.VALID_SECTIONS:
            return HttpResponse("Not found.", status=404, content_type="text/plain; charset=utf-8")
        xml_content = build_section_sitemap_xml(section, base_url_override=_resolve_base_url_override(request))
        return HttpResponse(xml_content, content_type="application/xml; charset=utf-8")


class PublicSeoHtmlView(View):
    """Serve SSR-hydrated initial HTML for public routes (bots, crawlers, or direct visits)."""

    def get(self, request, route_path: str = ""):
        clean_path = "/" + (route_path or "").lstrip("/")
        status_code, html_doc, ctx = render_public_ssr_html(
            clean_path,
            base_url_override=_resolve_base_url_override(request),
        )
        response = HttpResponse(html_doc, status=status_code, content_type="text/html; charset=utf-8")
        if ctx.get("robots"):
            response["X-Robots-Tag"] = ctx["robots"]
        return response


class PublicSeoMetaView(APIView):
    """GET /api/v1/seo/meta/?path=/product/... — Dynamic metadata & JSON-LD for SSR & client navigation."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        parameters=[OpenApiParameter("path", OpenApiTypes.STR, description="Target route path")],
        responses={200: OpenApiTypes.OBJECT},
        tags=["SEO Public"],
    )
    def get(self, request: Request) -> Response:
        path = request.query_params.get("path", "/")
        ctx = resolve_page_seo_context(path, base_url_override=_resolve_base_url_override(request))
        return Response(
            {
                "found": ctx["found"],
                "status_code": ctx["status_code"],
                "page_type": ctx["page_type"],
                "path": ctx["path"],
                "title": ctx["title"],
                "description": ctx["description"],
                "robots": ctx["robots"],
                "canonical": ctx["canonical"],
                "og_type": ctx["og_type"],
                "og_image": ctx["og_image"],
                "schemas": ctx["schemas"],
                "affiliate_disclosure_text": ctx["seo_cfg"].affiliate_disclosure_text,
            },
            status=status.HTTP_200_OK,
        )


class PublicBlogArticleListView(generics.ListAPIView):
    """GET /api/v1/blog/ — paginated published blog articles."""

    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = PublicBlogArticleListSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["title", "title_en", "excerpt"]

    def get_queryset(self):
        return list_blog_articles(
            published_only=True,
            category_slug=self.request.query_params.get("category"),
            search=self.request.query_params.get("search"),
        )


class PublicBlogArticleDetailView(APIView):
    """GET /api/v1/blog/<slug>/ — published blog article detail."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(responses={200: BlogArticleSerializer}, tags=["Blog"])
    def get(self, request: Request, slug: str) -> Response:
        article = get_object_or_404(
            BlogArticle.objects.select_related("category").prefetch_related("related_products"),
            slug=slug,
            is_published=True,
        )
        return Response(BlogArticleSerializer(article, context={"request": request}).data, status=status.HTTP_200_OK)
