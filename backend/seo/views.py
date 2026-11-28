from __future__ import annotations

from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import filters, generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

from admin_api.permissions import HasModulePermission, IsAdminStaff
from admin_api.services import get_client_ip, log_admin_action
from catalog.models import Category, Product
from seo.cwv_service import get_cwv_dashboard_summary, measure_page_speed_insights
from seo.gsc_service import (
    GscConfigurationError,
    get_gsc_dashboard_analytics,
    inspect_url_in_search_console,
    sync_search_console_data,
)
from seo.models import BlogArticle, SeoAlert, SeoRecommendation, SeoScanRun
from seo.recommendations import (
    apply_recommendation,
    generate_seo_recommendations,
    preview_recommendation,
    reject_recommendation,
)
from seo.selectors import (
    get_seo_overview_data,
    get_seo_settings,
    list_blog_articles,
    list_categories_for_seo,
    list_page_audit_results,
    list_products_for_seo,
    list_scan_runs,
    list_seo_alerts,
    list_seo_notifications,
    list_seo_recommendations,
)
from seo.serializers import (
    AdminCategorySeoSerializer,
    AdminProductSeoSerializer,
    AdminProductSeoUpdateSerializer,
    BlogArticleSerializer,
    SeoAlertSerializer,
    SeoAlertStatusUpdateSerializer,
    SeoNotificationSerializer,
    SeoPageAuditResultSerializer,
    SeoRecommendationSerializer,
    SeoScanRunSerializer,
    SeoSettingsSerializer,
)
from seo.services import (
    enqueue_seo_audit,
    mark_notifications_read,
    update_alert_status,
    update_category_seo,
    update_product_seo,
    update_seo_settings,
    verify_and_resolve_alert,
)
from seo.sitemaps import get_sitemap_health_summary
from seo.ssr_renderer import render_public_ssr_html
from seo.structured_data_validator import validate_html_structured_data, validate_json_ld_payload


class AdminSeoOverviewView(APIView):
    """GET /api/v1/admin/seo/overview/ — 17 real SEO KPIs & historical trend series."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]

    @extend_schema(responses={200: OpenApiTypes.OBJECT}, tags=["SEO Admin"])
    def get(self, request: Request) -> Response:
        return Response(get_seo_overview_data(), status=status.HTTP_200_OK)


class AdminSeoSettingsView(APIView):
    """GET/PATCH /api/v1/admin/seo/settings/ — Singleton SEO configuration."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff, HasModulePermission]

    def get_permissions(self):
        if self.request.method in {"PUT", "PATCH"}:
            self.required_perms = ("seo.change_seosettings",)
        else:
            self.required_perms = ("seo.view_seosettings",)
        return super().get_permissions()

    @extend_schema(responses={200: SeoSettingsSerializer}, tags=["SEO Admin"])
    def get(self, request: Request) -> Response:
        obj = get_seo_settings()
        return Response(SeoSettingsSerializer(obj).data, status=status.HTTP_200_OK)

    @extend_schema(request=SeoSettingsSerializer, responses={200: SeoSettingsSerializer}, tags=["SEO Admin"])
    def patch(self, request: Request) -> Response:
        obj = get_seo_settings()
        serializer = SeoSettingsSerializer(obj, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = update_seo_settings(
            validated_data=serializer.validated_data,
            actor=request.user,
            ip_address=get_client_ip(request),
        )
        return Response(SeoSettingsSerializer(updated).data, status=status.HTTP_200_OK)


class AdminSeoAuditRunView(APIView):
    """POST /api/v1/admin/seo/audit/run/ — Trigger full or targeted SEO audit."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff, HasModulePermission]
    required_perms = ("seo.add_seoscanrun",)

    @extend_schema(request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}, tags=["SEO Admin"])
    def post(self, request: Request) -> Response:
        scope = request.data.get("target_scope", "full_site")
        if scope not in {"full_site", "products", "categories", "brands", "articles", "pages", "single_url"}:
            return Response({"detail": "نطاق الفحص غير صالح."}, status=status.HTTP_400_BAD_REQUEST)
        target_url = str(request.data.get("target_url", "")).strip()
        if scope == "single_url" and not target_url:
            return Response({"detail": "أدخل الرابط المستهدف لفحص صفحة محددة."}, status=status.HTTP_400_BAD_REQUEST)
        immediate = bool(request.data.get("immediate", True))
        crawl_mode = request.data.get("crawl_mode", "auto")
        if crawl_mode not in {"auto", "http", "internal"}:
            crawl_mode = "auto"

        result = enqueue_seo_audit(
            trigger_type=SeoScanRun.TriggerType.SINGLE_URL if scope == "single_url" else SeoScanRun.TriggerType.MANUAL,
            target_scope=scope,
            target_url=target_url,
            actor=request.user,
            immediate=immediate,
            respect_rate_limit=False,
            crawl_mode=crawl_mode,
        )
        log_admin_action(
            user=request.user,
            action="run_seo_audit",
            resource_type="seo_scan_run",
            resource_id=str(result["scan_run"].pk),
            details={"scope": scope, "target_url": target_url, "immediate": immediate},
            ip_address=get_client_ip(request),
        )
        return Response(
            {
                "deduplicated": result.get("deduplicated", False),
                "queued": result.get("queued", False),
                "scan_run": SeoScanRunSerializer(result["scan_run"]).data,
            },
            status=status.HTTP_202_ACCEPTED if result.get("queued") else status.HTTP_200_OK,
        )


class AdminSeoScanHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/v1/admin/seo/scans/ — Paginated scan run history."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]
    serializer_class = SeoScanRunSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["trigger_type", "status", "target_scope"]
    ordering_fields = ["started_at", "score", "issues_found"]

    def get_queryset(self):
        return list_scan_runs()


class AdminSeoPageAuditResultViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/v1/admin/seo/audit-results/ — Paginated 20-point page audit outputs."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]
    serializer_class = SeoPageAuditResultSerializer
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["seo_score", "response_time_ms", "word_count", "audited_at"]

    def get_queryset(self):
        scan_id = self.request.query_params.get("scan_run")
        return list_page_audit_results(
            scan_run_id=int(scan_id) if scan_id and scan_id.isdigit() else None,
            page_type=self.request.query_params.get("page_type"),
            indexable=self.request.query_params.get("is_indexable"),
            search=self.request.query_params.get("search"),
        )


class AdminSeoAlertViewSet(viewsets.ReadOnlyModelViewSet):
    """Manage SEO Alerts with strict verify-before-resolve enforcement."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]
    serializer_class = SeoAlertSerializer
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["detected_at", "severity", "status"]

    def get_queryset(self):
        qp = self.request.query_params
        return list_seo_alerts(
            severity=qp.get("severity"),
            status=qp.get("status"),
            page_type=qp.get("page_type"),
            issue_type=qp.get("issue_type"),
            search=qp.get("search"),
        )

    @action(detail=True, methods=["patch"], url_path="status")
    def update_status(self, request: Request, pk: str | None = None) -> Response:
        alert = self.get_object()
        serializer = SeoAlertStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = update_alert_status(
            alert=alert,
            new_status=serializer.validated_data["status"],
            actor=request.user,
            resolution_note=serializer.validated_data.get("resolution_note", ""),
            ip_address=get_client_ip(request),
        )
        return Response(SeoAlertSerializer(updated).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="verify-resolve")
    def verify_resolve(self, request: Request, pk: str | None = None) -> Response:
        alert = self.get_object()
        res = verify_and_resolve_alert(
            alert=alert,
            actor=request.user,
            ip_address=get_client_ip(request),
        )
        return Response(
            {
                "resolved": res["resolved"],
                "alert": SeoAlertSerializer(res["alert"]).data,
                "scan_run": SeoScanRunSerializer(res["scan_run"]).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminSeoNotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """Notifications Center list, unread badge counts, and mark-read actions."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]
    serializer_class = SeoNotificationSerializer

    def get_queryset(self):
        qp = self.request.query_params
        return list_seo_notifications(
            unread_only=qp.get("unread") in {"1", "true", "yes"},
            severity=qp.get("severity"),
            status_snapshot=qp.get("status"),
            page_type=qp.get("page_type"),
            search=qp.get("search"),
        )

    @action(detail=False, methods=["get"], url_path="badge")
    def badge(self, request: Request) -> Response:
        qs = self.get_queryset()
        return Response(
            {
                "unread_count": qs.filter(is_read=False).count(),
                "critical_unread_count": qs.filter(is_read=False, severity="critical").count(),
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"], url_path="read")
    def mark_read(self, request: Request, pk: str | None = None) -> Response:
        notif = self.get_object()
        mark_notifications_read(notification_id=notif.pk)
        notif.refresh_from_db()
        return Response(SeoNotificationSerializer(notif).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["post"], url_path="read-all")
    def mark_all_read(self, request: Request) -> Response:
        updated = mark_notifications_read(mark_all=True)
        return Response({"marked_read": updated}, status=status.HTTP_200_OK)


class AdminSeoRecommendationViewSet(viewsets.ReadOnlyModelViewSet):
    """Smart SEO Recommendations with Preview, Edit-before-Apply, Apply, and Reject."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]
    serializer_class = SeoRecommendationSerializer

    def get_queryset(self):
        qp = self.request.query_params
        return list_seo_recommendations(
            status=qp.get("status"),
            priority=qp.get("priority"),
            target_type=qp.get("target_type"),
            search=qp.get("search"),
        )

    @action(detail=False, methods=["post"], url_path="generate")
    def generate(self, request: Request) -> Response:
        created = generate_seo_recommendations()
        return Response({"created_count": created}, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get"], url_path="preview")
    def preview(self, request: Request, pk: str | None = None) -> Response:
        rec = self.get_object()
        return Response(preview_recommendation(rec), status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="apply")
    def apply(self, request: Request, pk: str | None = None) -> Response:
        rec = self.get_object()
        edited = request.data.get("edited_changes")
        if edited is not None and not isinstance(edited, dict):
            return Response({"detail": "edited_changes يجب أن يكون كائناً صالحاً."}, status=status.HTTP_400_BAD_REQUEST)
        updated = apply_recommendation(
            rec=rec,
            actor=request.user,
            edited_changes=edited,
            ip_address=get_client_ip(request),
        )
        return Response(SeoRecommendationSerializer(updated).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="reject")
    def reject(self, request: Request, pk: str | None = None) -> Response:
        rec = self.get_object()
        reason = str(request.data.get("reason", ""))
        updated = reject_recommendation(
            rec=rec,
            actor=request.user,
            reason=reason,
            ip_address=get_client_ip(request),
        )
        return Response(SeoRecommendationSerializer(updated).data, status=status.HTTP_200_OK)


class AdminProductSeoListView(generics.ListAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]
    serializer_class = AdminProductSeoSerializer

    def get_queryset(self):
        return list_products_for_seo(
            search=self.request.query_params.get("search"),
            missing_only=self.request.query_params.get("missing_only") in {"1", "true"},
        )


class AdminProductSeoDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff, HasModulePermission]
    required_perms = ("catalog.change_product",)

    @extend_schema(request=AdminProductSeoUpdateSerializer, responses={200: AdminProductSeoSerializer}, tags=["SEO Admin"])
    def patch(self, request: Request, pk: int) -> Response:
        product = get_object_or_404(Product.objects.prefetch_related("images"), pk=pk)
        serializer = AdminProductSeoUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = update_product_seo(
            product=product,
            validated_data=serializer.validated_data,
            actor=request.user,
            ip_address=get_client_ip(request),
        )
        return Response(AdminProductSeoSerializer(updated).data, status=status.HTTP_200_OK)


class AdminCategorySeoListView(generics.ListAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]
    serializer_class = AdminCategorySeoSerializer

    def get_queryset(self):
        return list_categories_for_seo(search=self.request.query_params.get("search"))


class AdminCategorySeoDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff, HasModulePermission]
    required_perms = ("catalog.change_category",)

    @extend_schema(request=AdminCategorySeoSerializer, responses={200: AdminCategorySeoSerializer}, tags=["SEO Admin"])
    def patch(self, request: Request, pk: int) -> Response:
        category = get_object_or_404(Category, pk=pk)
        serializer = AdminCategorySeoSerializer(category, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = update_category_seo(
            category=category,
            validated_data=serializer.validated_data,
            actor=request.user,
            ip_address=get_client_ip(request),
        )
        return Response(AdminCategorySeoSerializer(updated).data, status=status.HTTP_200_OK)


class AdminBlogArticleViewSet(viewsets.ModelViewSet):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]
    serializer_class = BlogArticleSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["is_published", "category"]
    search_fields = ["title", "title_en", "slug", "focus_keyword"]

    def get_queryset(self):
        return list_blog_articles(published_only=False)

    def perform_create(self, serializer):
        instance = serializer.save()
        log_admin_action(
            user=self.request.user,
            action="create_blog_article",
            resource_type="blog_article",
            resource_id=str(instance.pk),
            ip_address=get_client_ip(self.request),
        )

    def perform_update(self, serializer):
        instance = serializer.save()
        log_admin_action(
            user=self.request.user,
            action="update_blog_article",
            resource_type="blog_article",
            resource_id=str(instance.pk),
            ip_address=get_client_ip(self.request),
        )

    def perform_destroy(self, instance):
        rid = str(instance.pk)
        instance.delete()
        log_admin_action(
            user=self.request.user,
            action="delete_blog_article",
            resource_type="blog_article",
            resource_id=rid,
            ip_address=get_client_ip(self.request),
        )


class AdminSeoSitemapStatusView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]

    @extend_schema(responses={200: OpenApiTypes.OBJECT}, tags=["SEO Admin"])
    def get(self, request: Request) -> Response:
        return Response(get_sitemap_health_summary(), status=status.HTTP_200_OK)


class AdminStructuredDataValidatorView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]

    @extend_schema(request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}, tags=["SEO Admin"])
    def post(self, request: Request) -> Response:
        raw_jsonld = request.data.get("json_ld")
        path = request.data.get("path")
        if raw_jsonld:
            return Response(validate_json_ld_payload(str(raw_jsonld)), status=status.HTTP_200_OK)
        if path:
            status_code, html_doc, _ = render_public_ssr_html(str(path), include_spa_bundle=False)
            report = validate_html_structured_data(html_doc)
            report["path"] = str(path)
            report["http_status"] = status_code
            return Response(report, status=status.HTTP_200_OK)
        return Response({"detail": "أدخل كود json_ld أو مسار الصفحة path للتحقق."}, status=status.HTTP_400_BAD_REQUEST)


class AdminSearchConsoleView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]

    @extend_schema(
        parameters=[OpenApiParameter("days", OpenApiTypes.INT)],
        responses={200: OpenApiTypes.OBJECT},
        tags=["SEO Admin"],
    )
    def get(self, request: Request) -> Response:
        days_raw = request.query_params.get("days", "28")
        days = int(days_raw) if str(days_raw).isdigit() else 28
        return Response(get_gsc_dashboard_analytics(days=max(7, min(days, 90))), status=status.HTTP_200_OK)


class AdminSearchConsoleSyncView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff, HasModulePermission]
    required_perms = ("seo.change_seosettings",)

    @extend_schema(request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}, tags=["SEO Admin"])
    def post(self, request: Request) -> Response:
        days = int(request.data.get("days", 28))
        try:
            result = sync_search_console_data(days=days)
            return Response(result, status=status.HTTP_200_OK)
        except GscConfigurationError as exc:
            return Response({"detail": str(exc), "requires_manual_configuration": True}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response({"detail": f"تعذر مزامنة Search Console: {exc}"}, status=status.HTTP_502_BAD_GATEWAY)


class AdminSearchConsoleInspectView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff, HasModulePermission]
    required_perms = ("seo.change_seosettings",)

    @extend_schema(request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}, tags=["SEO Admin"])
    def post(self, request: Request) -> Response:
        url = str(request.data.get("url", "")).strip()
        if not url:
            return Response({"detail": "أدخل الرابط الكامل لفحصه في Google Search Console."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            record = inspect_url_in_search_console(inspection_url=url)
            return Response(
                {
                    "inspected_url": record.inspected_url,
                    "verdict": record.verdict,
                    "coverage_state": record.coverage_state,
                    "indexing_state": record.indexing_state,
                    "last_crawl_time": record.last_crawl_time,
                    "google_canonical": record.google_canonical,
                    "user_canonical": record.user_canonical,
                    "mobile_usability_verdict": record.mobile_usability_verdict,
                    "rich_results_verdict": record.rich_results_verdict,
                    "inspected_at": record.inspected_at,
                },
                status=status.HTTP_200_OK,
            )
        except GscConfigurationError as exc:
            return Response({"detail": str(exc), "requires_manual_configuration": True}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response({"detail": f"تعذر فحص الرابط في Search Console: {exc}"}, status=status.HTTP_502_BAD_GATEWAY)


class AdminCoreWebVitalsView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]

    @extend_schema(responses={200: OpenApiTypes.OBJECT}, tags=["SEO Admin"])
    def get(self, request: Request) -> Response:
        return Response(get_cwv_dashboard_summary(), status=status.HTTP_200_OK)

    @extend_schema(request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}, tags=["SEO Admin"])
    def post(self, request: Request) -> Response:
        url = str(request.data.get("url", "")).strip()
        page_type = str(request.data.get("page_type", "other")).strip()
        strategy = str(request.data.get("strategy", "mobile")).strip()
        if not url:
            return Response({"detail": "أدخل الرابط المراد قياسه عبر PageSpeed Insights."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            result = measure_page_speed_insights(url=url, page_type=page_type, strategy=strategy)
            return Response(result, status=status.HTTP_200_OK)
        except RuntimeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response({"detail": f"تعذر جلب قياسات الأداء: {exc}"}, status=status.HTTP_502_BAD_GATEWAY)
