"""
orders.tasks

Celery background tasks for order stock reservation cleanup.
"""
import datetime
from celery import shared_task
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from catalog.models import Product
from notifications.models import NotificationChannel, NotificationLog
from notifications.services import send_notification
from .models import Order, OrderStatus, StockReservation


@shared_task(name="orders.tasks.release_expired_stock_reservations")
def release_expired_stock_reservations() -> int:
    """
    Finds expired unconfirmed stock reservations (older than 15 mins for NEW orders)
    and returns reserved inventory to product stock_quantity.
    """
    now = timezone.now()
    released_count = 0

    with transaction.atomic():
        expired_reservations = (
            StockReservation.objects.select_for_update()
            .filter(
                is_released=False,
                expires_at__lte=now,
                order__status=OrderStatus.NEW,
            )
            .select_related("product")
        )

        for res in expired_reservations:
            Product.objects.filter(pk=res.product_id).update(
                stock_quantity=F("stock_quantity") + res.quantity
            )
            res.is_released = True
            res.save(update_fields=["is_released"])
            released_count += 1

    return released_count


@shared_task(name="orders.tasks.detect_abandoned_carts_and_notify")
def detect_abandoned_carts_and_notify() -> int:
    """
    Identifies abandoned checkouts / orders in NEW status created between 2 and 24 hours ago,
    ensures they haven't already received a recovery notification, and sends a recovery reminder.
    """
    now = timezone.now()
    two_hours_ago = now - datetime.timedelta(hours=2)
    twenty_four_hours_ago = now - datetime.timedelta(hours=24)

    abandoned_orders = (
        Order.objects.filter(
            status=OrderStatus.NEW,
            created_at__gte=twenty_four_hours_ago,
            created_at__lte=two_hours_ago,
        )
        .exclude(phone="")
        .select_related("customer")
    )

    notified_count = 0
    for order in abandoned_orders:
        already_notified = NotificationLog.objects.filter(
            metadata__order_number=order.number,
            metadata__type="abandoned_cart_reminder",
        ).exists()

        if already_notified:
            continue

        send_notification(
            recipient=order.phone,
            channel=NotificationChannel.SMS,
            content=(
                f"عزيزنا العميل في مكتبة جرير، سلتك بانتظارك! أكمل طلبك رقم {order.number} "
                f"بمبلغ {order.total} ر.س قبل نفاد الكمية. https://jarir.com/track?number={order.number}"
            ),
            subject="سلتك في انتظارك في مكتبة جرير",
            metadata={
                "order_number": order.number,
                "type": "abandoned_cart_reminder",
            },
        )
        notified_count += 1

    return notified_count
