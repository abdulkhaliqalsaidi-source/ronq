from django.db.models import Count
from django.utils import timezone

from .models import AffiliateStore, ClickLog, ProductOffer


def get_public_stores():
    return AffiliateStore.objects.filter(is_active=True).order_by("name", "network")


def get_public_product_offers(*, product):
    return (
        ProductOffer.objects.filter(product=product, is_active=True, store__is_active=True)
        .select_related("store", "variant")
        .order_by("price_sar", "id")
    )


def get_offer_summaries(product_ids):
    """Return current, available offer summaries with one bounded query."""
    ids = set(product_ids)
    result = {product_id: {"best_price_sar": None, "offer_count": 0} for product_id in ids}
    offers = ProductOffer.objects.filter(
        product_id__in=ids, is_active=True, store__is_active=True, in_stock=True,
    ).select_related("store")
    now = timezone.now()
    for offer in offers:
        if offer.is_stale(now=now):
            continue
        summary = result[offer.product_id]
        summary["offer_count"] += 1
        current = summary["best_price_sar"]
        if current is None or offer.price_sar < current:
            summary["best_price_sar"] = offer.price_sar
    return result


def get_best_original_prices(product_ids) -> dict[int, str | None]:
    """Return original_price_sar of the lowest-priced fresh available offer when a discount exists."""
    ids = set(product_ids)
    best_price: dict[int, tuple] = {}
    offers = ProductOffer.objects.filter(
        product_id__in=ids, is_active=True, store__is_active=True, in_stock=True,
    ).select_related("store")
    now = timezone.now()
    for offer in offers:
        if offer.is_stale(now=now):
            continue
        current = best_price.get(offer.product_id)
        if current is None or offer.price_sar < current[0]:
            original = offer.original_price_sar
            valid_orig = str(original) if (original is not None and original > offer.price_sar) else None
            best_price[offer.product_id] = (offer.price_sar, valid_orig)
    return {pid: best_price[pid][1] for pid in ids if pid in best_price and best_price[pid][1]}


def get_click_analytics(*, start_date=None, end_date=None, store_id=None, product_id=None):
    today = timezone.localdate()
    base = ClickLog.objects.select_related("offer__store", "offer__product")
    if store_id:
        base = base.filter(offer__store_id=store_id)
    if product_id:
        base = base.filter(offer__product_id=product_id)
    if start_date:
        base = base.filter(clicked_at__date__gte=start_date)
    if end_date:
        base = base.filter(clicked_at__date__lte=end_date)

    by_day = (base.values("clicked_at__date").annotate(clicks=Count("id")).order_by("clicked_at__date"))
    by_store = (
        base.values("offer__store_id", "offer__store__name")
        .annotate(clicks=Count("id")).order_by("-clicks", "offer__store__name")[:20]
    )
    by_product = (
        base.values("offer__product_id", "offer__product__name", "offer__product__slug")
        .annotate(clicks=Count("id")).order_by("-clicks", "offer__product__name")[:20]
    )
    active_offer_count = ProductOffer.objects.filter(is_active=True, store__is_active=True).count()
    offers_with_clicks = base.values("offer_id").distinct().count()
    month_start = today.replace(day=1)
    return {
        "total_clicks": base.count(),
        "today_clicks": base.filter(clicked_at__date=today).count(),
        "month_clicks": base.filter(clicked_at__date__gte=month_start).count(),
        "active_offers_without_clicks": max(0, active_offer_count - offers_with_clicks),
        "by_day": list(by_day),
        "by_store": list(by_store),
        "by_product": list(by_product),
    }
