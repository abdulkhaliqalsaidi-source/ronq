from __future__ import annotations

import logging
from typing import Any

from django.db import transaction
from django.utils import timezone

from admin_api.services import log_admin_action
from catalog.models import Brand, Category, Product
from core.models import StaticPage, StoreSettings
from seo.gsc_service import get_gsc_dashboard_analytics
from seo.models import (
    BlogArticle,
    SeoAlert,
    SeoPageAuditResult,
    SeoRecommendation,
    SeoScanRun,
)
from seo.notifications_service import dispatch_seo_notification

logger = logging.getLogger(__name__)


def _product_grounded_description(product: Product, store_name: str) -> str:
    """Synthesize a factual Arabic SEO description strictly from verified DB attributes."""
    parts = [product.name]
    if product.brand_id and product.brand:
        parts.append(f"من {product.brand.name}")
    if product.category_id and product.category:
        parts.append(f"ضمن قسم {product.category.name}")
    attrs = [
        f"{k}: {v}"
        for k, v in (product.attributes or {}).items()
        if not str(k).startswith("_") and v
    ][:2]
    attr_clause = f" ({'، '.join(attrs)})" if attrs else ""
    return f"قارن عروض { ' '.join(parts) }{attr_clause} عبر المتاجر الشريكة المعتمدة على منصة {store_name}.".strip()[:160]


def _product_grounded_title(product: Product, store_name: str) -> str:
    brand_part = f" - {product.brand.name}" if product.brand_id and product.brand else ""
    cat_part = f" | {product.category.name}" if product.category_id and product.category else ""
    base = f"{product.name}{brand_part}{cat_part}"
    if len(base) + len(store_name) + 3 <= 62:
        return f"{base} | {store_name}"
    return base[:62]


def _create_recommendation_if_new(**kwargs: Any) -> SeoRecommendation | None:
    existing = SeoRecommendation.objects.filter(
        recommendation_type=kwargs["recommendation_type"],
        affected_url=kwargs["affected_url"],
        status=SeoRecommendation.Status.PENDING,
    ).first()
    if existing:
        return None
    rec = SeoRecommendation.objects.create(**kwargs)
    return rec


def generate_seo_recommendations(*, scan_run: SeoScanRun | None = None) -> int:
    """Generate practical, non-fabricated recommendations from real audit data, DB entities, and GSC."""
    store = StoreSettings.get_solo()
    store_name = store.store_name or "رَوْنَق"
    created = 0

    # 1. Products missing SEO description / title / alt / affiliate content / internal links
    products = (
        Product.objects.filter(is_active=True)
        .select_related("category", "brand")
        .prefetch_related("images")[:150]
    )
    for prod in products:
        url = f"/product/{prod.slug}"
        if not (prod.seo_description or "").strip():
            proposed_desc = _product_grounded_description(prod, store_name)
            rec = _create_recommendation_if_new(
                recommendation_type="meta_description",
                target_type="product",
                target_id=str(prod.pk),
                affected_url=url,
                problem_summary=f"صفحة المنتج '{prod.name}' لا تحتوي على Meta Description مخصص.",
                recommendation_text=f"إضافة وصف Meta Description مستند إلى بيانات المنتج الحقيقية: {proposed_desc}",
                reason="الوصف الدقيق يرفع نسبة النقر من نتائج البحث ويزود الباحث بسياق حقيقي قبل الدخول.",
                priority=SeoRecommendation.Priority.HIGH,
                expected_impact="تحسين CTR وظهور مقتطف أوضح في نتائج البحث.",
                how_to_apply="راجع الوصف المقترح وعدّله عند الحاجة ثم اضغط (تطبيق التوصية).",
                proposed_changes={"field": "seo_description", "current": prod.seo_description, "proposed": proposed_desc},
            )
            if rec:
                created += 1

        if not (prod.seo_title or "").strip():
            proposed_title = _product_grounded_title(prod, store_name)
            rec = _create_recommendation_if_new(
                recommendation_type="meta_title",
                target_type="product",
                target_id=str(prod.pk),
                affected_url=url,
                problem_summary=f"المنتج '{prod.name}' يفتقر إلى عنوان SEO مخصص.",
                recommendation_text=f"اعتماد عنوان SEO فريد بطول مناسب: {proposed_title}",
                reason="يساعد العنوان الفريد المتضمن لاسم العلامة والقسم على منع التكرار وتحسين الملاءمة.",
                priority=SeoRecommendation.Priority.HIGH,
                expected_impact="وضوح أفضل في نتائج البحث ومنع تعارض العناوين.",
                how_to_apply="انقر معاينة وتطبيق لحفظ seo_title للمنتج.",
                proposed_changes={"field": "seo_title", "current": prod.seo_title, "proposed": proposed_title},
            )
            if rec:
                created += 1

        if not (prod.primary_image_alt or "").strip():
            alt_parts = [prod.name]
            if prod.brand_id and prod.brand:
                alt_parts.append(prod.brand.name)
            proposed_alt = " — ".join(alt_parts)[:200]
            rec = _create_recommendation_if_new(
                recommendation_type="image_alt",
                target_type="product",
                target_id=str(prod.pk),
                affected_url=url,
                problem_summary=f"الصورة الرئيسية للمنتج '{prod.name}' دون نص بديل Alt Text.",
                recommendation_text=f"تعيين نص بديل وصفي للصورة الرئيسية: {proposed_alt}",
                reason="يدعم فهرسة الصور في Google Images وإمكانية الوصول لقارئات الشاشة.",
                priority=SeoRecommendation.Priority.HIGH,
                expected_impact="تحسين إمكانية الوصول وظهور الصور في نتائج البحث.",
                how_to_apply="تطبيق التوصية لتحديث حقل primary_image_alt.",
                proposed_changes={"field": "primary_image_alt", "current": prod.primary_image_alt, "proposed": proposed_alt},
            )
            if rec:
                created += 1

        editorial = prod.affiliate_content or {}
        if not editorial.get("overview") or not editorial.get("buying_advice"):
            rec = _create_recommendation_if_new(
                recommendation_type="affiliate_content",
                target_type="product",
                target_id=str(prod.pk),
                affected_url=url,
                problem_summary=f"المحتوى التحريري المضاف للمنتج '{prod.name}' غير مكتمل.",
                recommendation_text="أضف أقسام: النظرة العامة، المميزات والعيوب الموثقة، لمن يناسب المنتج، ونصائح الشراء.",
                reason="صفحات الأفلييت ذات القيمة المضافة الحقيقية تتفوق على صفحات المواصفات المقتضبة وتلبي معايير الجودة.",
                priority=SeoRecommendation.Priority.MEDIUM,
                expected_impact="رفع جودة المحتوى وتقليل مؤشر Thin Content وزيادة ثقة المتسوق.",
                how_to_apply="افتح محرر SEO المنتجات وأكمل بيانات النظرة العامة ونصائح الشراء من معلومات موثقة فقط.",
                proposed_changes={
                    "field": "affiliate_content_guidance",
                    "missing_sections": [
                        s for s in ("overview", "pros", "cons", "who_should_buy", "buying_advice")
                        if not editorial.get(s)
                    ],
                },
            )
            if rec:
                created += 1

    # 2. Categories lacking useful description or SEO meta
    for cat in Category.objects.filter(is_active=True)[:80]:
        url = f"/category/{cat.slug}"
        if len((cat.description or "").strip()) < 30:
            proposed_cat_desc = (
                f"دليل مقارنة عروض ومنتجات {cat.name} عبر المتاجر الشريكة المعتمدة في السعودية والخليج. "
                f"قارن المواصفات والأسعار المحدّثة واختر العرض الأنسب."
            )
            rec = _create_recommendation_if_new(
                recommendation_type="category_description",
                target_type="category",
                target_id=str(cat.pk),
                affected_url=url,
                problem_summary=f"القسم '{cat.name}' يفتقر لوصف تحريري مفيد.",
                recommendation_text="إضافة فقرة تمهيدية مفيدة توضح محتوى القسم ومعايير المقارنة.",
                reason="الأوصاف الواضحة للأقسام تحسّن تجربة المستخدم وتدعم الترتيب للكلمات الفئوية.",
                priority=SeoRecommendation.Priority.MEDIUM,
                expected_impact="تقوية صفحة التصنيف في نتائج البحث وزيادة التفاعل.",
                how_to_apply="راجع النص المقترح وعدّله بما يناسب منتجات القسم ثم اضغط تطبيق.",
                proposed_changes={"field": "description", "current": cat.description, "proposed": proposed_cat_desc},
            )
            if rec:
                created += 1

    # 3. Duplicate titles / low internal links / performance alerts from latest audit
    duplicate_alerts = SeoAlert.objects.filter(
        rule_code="duplicate_title",
        status__in=[SeoAlert.Status.NEW, SeoAlert.Status.IN_PROGRESS],
    )[:20]
    for alert in duplicate_alerts:
        rec = _create_recommendation_if_new(
            alert=alert,
            recommendation_type="unique_title",
            target_type=alert.page_type or "url",
            affected_url=alert.affected_url,
            problem_summary=f"عنوان مكرر في {alert.affected_url}",
            recommendation_text="تخصيص عنوان فريد يتضمن اسم المنتج أو العلامة أو القسم لتمييز الصفحة عن بقية الصفحات.",
            reason="العناوين المكررة تربك محركات البحث وتقلل فرص النقر.",
            priority=SeoRecommendation.Priority.HIGH,
            expected_impact="تجنب التنافس الداخلي وتحسين وضوح الصفحة في SERP.",
            how_to_apply="عدّل seo_title للكيان المرتبط بالرابط وأعد الفحص.",
            proposed_changes={"affected_url": alert.affected_url, "evidence": alert.evidence},
        )
        if rec:
            created += 1

    perf_pages = SeoPageAuditResult.objects.filter(response_time_ms__gt=1500).order_by("-audited_at")[:10]
    for p in perf_pages:
        rec = _create_recommendation_if_new(
            recommendation_type="performance",
            target_type=p.page_type,
            target_id=p.object_id,
            affected_url=p.url_path,
            problem_summary=f"بطء استجابة الصفحة {p.url_path} ({p.response_time_ms} ms)",
            recommendation_text="تفعيل التخزين المؤقت للصفحات القابلة للفهرسة، مراجعة استعلامات select_related، وضغط الصور بصيغة WebP.",
            reason="زمن استجابة الخادم المرتفع يؤثر مباشرة على LCP وميزانية الزحف.",
            priority=SeoRecommendation.Priority.MEDIUM,
            expected_impact="تحسين سرعة التحميل ومؤشر LCP وتجربة الجوال.",
            how_to_apply="توصية تقنية تتطلب مراجعة المطور على الاستعلامات أو إعدادات التخزين المؤقت في Nginx/Redis.",
            proposed_changes={"response_time_ms": p.response_time_ms},
        )
        if rec:
            created += 1

    # 4. GSC-driven recommendations ONLY if real GSC data exists
    gsc = get_gsc_dashboard_analytics()
    if gsc["has_data"]:
        for page in gsc["high_impressions_low_ctr_pages"][:10]:
            rec = _create_recommendation_if_new(
                recommendation_type="gsc_ctr_optimization",
                target_type="url",
                affected_url=page["page_url"],
                problem_summary=f"ظهور مرتفع ({page['impressions']} مرة) مع نسبة نقر منخفضة ({page['ctr_pct']}%)",
                recommendation_text="مراجعة عنوان SEO والوصف التعريفي ومواءمتهما مع نية البحث الفعلية للكلمات الظاهرة في Search Console.",
                reason="تحسين جاذبية العنوان والوصف لصفحة تحصل على مرات ظهور عالية يزيد الزيارات دون الحاجة لروابط إضافية.",
                priority=SeoRecommendation.Priority.HIGH,
                expected_impact="رفع معدل النقر CTR للزيارات العضوية الحالية.",
                how_to_apply="قارن الكلمات المفتاحية لهذه الصفحة في تبويب Search Console وحدّث seo_title وseo_description يدوياً.",
                proposed_changes={"impressions": page["impressions"], "ctr_pct": page["ctr_pct"], "avg_position": page["avg_pos"]},
            )
            if rec:
                created += 1

        for page in gsc["pages_losing_traffic"][:10]:
            rec = _create_recommendation_if_new(
                recommendation_type="gsc_traffic_drop_review",
                target_type="url",
                affected_url=page["page_url"],
                problem_summary=f"تراجع النقرات بنسبة {page['drop_pct']}% مقارنة بالفترة السابقة",
                recommendation_text="مراجعة شاملة تشمل: حالة الفهرسة في URL Inspection، حداثة المحتوى، المنافسة في نتائج البحث، والتغييرات الفنية الأخيرة (دون افتراض سبب تقني وحيد).",
                reason="انخفاض النقرات قد ينتج عن تغيّر نية البحث أو موسمية أو منافسة أو فهرسة، لذا يلزم تشخيص متعدد المحاور.",
                priority=SeoRecommendation.Priority.HIGH,
                expected_impact="تحديد السبب الفعلي للتراجع ومعالجته بدقة.",
                how_to_apply="افحص الرابط في أداة URL Inspection وأعد فحصه في SEO Audit وقارن التغييرات التحريرية.",
                proposed_changes=page,
            )
            if rec:
                created += 1

    if created > 0:
        dispatch_seo_notification(
            title=f"تم توليد {created} توصية SEO جديدة",
            message="توصيات عملية بانتظار المراجعة والموافقة قبل تطبيق أي تعديل.",
            notification_type="recommendation_new",
            severity="low",
            scan_run=scan_run,
        )
    return created


def preview_recommendation(rec: SeoRecommendation) -> dict[str, Any]:
    changes = rec.edited_changes if rec.edited_changes else rec.proposed_changes
    return {
        "id": rec.pk,
        "recommendation_type": rec.recommendation_type,
        "target_type": rec.target_type,
        "target_id": rec.target_id,
        "affected_url": rec.affected_url,
        "status": rec.status,
        "changes": changes,
        "auto_applicable": bool(isinstance(changes, dict) and changes.get("field") in {
            "seo_title", "seo_description", "primary_image_alt", "description", "meta_title", "meta_description",
        } and rec.target_id),
    }


@transaction.atomic
def apply_recommendation(
    *,
    rec: SeoRecommendation,
    actor,
    edited_changes: dict[str, Any] | None = None,
    ip_address: str | None = None,
) -> SeoRecommendation:
    """Apply an admin-approved recommendation safely with explicit field allowlist and audit logging."""
    if rec.status == SeoRecommendation.Status.APPLIED:
        return rec
    if edited_changes:
        rec.edited_changes = edited_changes

    payload = rec.edited_changes if rec.edited_changes else rec.proposed_changes
    field = payload.get("field") if isinstance(payload, dict) else None
    new_val = payload.get("proposed") if isinstance(payload, dict) else None

    applied_to_db = False
    if field and new_val is not None and rec.target_id:
        if rec.target_type == "product" and field in {"seo_title", "seo_description", "primary_image_alt"}:
            prod = Product.objects.get(pk=int(rec.target_id))
            setattr(prod, field, str(new_val)[:500])
            prod.save(update_fields=[field])
            applied_to_db = True
        elif rec.target_type == "category" and field in {"seo_title", "seo_description", "description", "image_alt"}:
            cat = Category.objects.get(pk=int(rec.target_id))
            setattr(cat, field, str(new_val)[:2000])
            cat.save(update_fields=[field])
            applied_to_db = True
        elif rec.target_type == "brand" and field in {"seo_title", "seo_description", "description"}:
            brand = Brand.objects.get(pk=int(rec.target_id))
            setattr(brand, field, str(new_val)[:2000])
            brand.save(update_fields=[field])
            applied_to_db = True
        elif rec.target_type == "article" and field in {"seo_title", "seo_description", "featured_image_alt"}:
            art = BlogArticle.objects.get(pk=int(rec.target_id))
            setattr(art, field, str(new_val)[:500])
            art.save(update_fields=[field])
            applied_to_db = True
        elif rec.target_type in {"static", "landing"} and field in {"meta_title", "meta_description"}:
            sp = StaticPage.objects.get(pk=int(rec.target_id))
            setattr(sp, field, str(new_val)[:500])
            sp.save(update_fields=[field])
            applied_to_db = True

    rec.status = SeoRecommendation.Status.APPLIED if applied_to_db else SeoRecommendation.Status.NEEDS_REVIEW
    rec.reviewed_by = actor
    rec.applied_at = timezone.now() if applied_to_db else None
    rec.save(update_fields=["edited_changes", "status", "reviewed_by", "applied_at"])

    log_admin_action(
        user=actor,
        action="apply_seo_recommendation",
        resource_type="seo_recommendation",
        resource_id=str(rec.pk),
        details={"target_type": rec.target_type, "target_id": rec.target_id, "field": field, "applied_to_db": applied_to_db},
        ip_address=ip_address,
    )
    return rec


@transaction.atomic
def reject_recommendation(*, rec: SeoRecommendation, actor, reason: str = "", ip_address: str | None = None) -> SeoRecommendation:
    rec.status = SeoRecommendation.Status.REJECTED
    rec.rejection_reason = (reason or "").strip()[:1000]
    rec.reviewed_by = actor
    rec.save(update_fields=["status", "rejection_reason", "reviewed_by"])
    log_admin_action(
        user=actor,
        action="reject_seo_recommendation",
        resource_type="seo_recommendation",
        resource_id=str(rec.pk),
        details={"reason": rec.rejection_reason},
        ip_address=ip_address,
    )
    return rec
