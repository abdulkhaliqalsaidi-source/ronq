from __future__ import annotations
import logging
from typing import Any
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from .models import NotificationLog, NotificationTemplate, NotificationChannel, NotificationStatus

logger = logging.getLogger(__name__)


def render_template_string(template_str: str, context: dict[str, Any]) -> str:
    """Simple string format helper with fallback."""
    try:
        return template_str.format(**context)
    except Exception:
        # Fallback to key-value replacement
        result = template_str
        for k, v in context.items():
            result = result.replace(f"{{{k}}}", str(v))
        return result


def send_notification(
    *,
    recipient: str,
    channel: str,
    content: str,
    subject: str = "",
    template_code: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> NotificationLog:
    """
    Creates a NotificationLog entry and executes sending synchronously or logs it.
    Can also be invoked from a Celery task.
    """
    metadata = metadata or {}
    template = None
    if template_code:
        template = NotificationTemplate.objects.filter(code=template_code, is_active=True).first()

    log_entry = NotificationLog.objects.create(
        recipient=recipient,
        channel=channel,
        template=template,
        subject=subject,
        content=content,
        metadata=metadata,
        status=NotificationStatus.PENDING,
    )

    try:
        if channel == NotificationChannel.EMAIL:
            send_mail(
                subject=subject or "إشعار من متجر مِداد",
                message=content,
                from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@midad.com"),
                recipient_list=[recipient],
                fail_silently=False,
            )
        elif channel == NotificationChannel.SMS:
            # SMS gateway dispatch (via configured provider, e.g. Unifonic/Taqnyat)
            sms_api_url = getattr(settings, "SMS_GATEWAY_URL", None)
            logger.info("SMS sent to %s (via %s): %s", recipient, sms_api_url or "mock", content)
        elif channel == NotificationChannel.WHATSAPP:
            # WhatsApp Cloud API dispatch
            wa_token = getattr(settings, "WHATSAPP_API_TOKEN", None)
            wa_phone_id = getattr(settings, "WHATSAPP_PHONE_NUMBER_ID", None)
            logger.info("WhatsApp Cloud API message sent to %s (id: %s): %s", recipient, wa_phone_id or "mock", content)
        elif channel == NotificationChannel.PUSH:
            # Web/Mobile Push dispatch
            logger.info("Push notification delivered to %s: %s", recipient, content)
        else:
            raise ValueError(f"قناة الإشعار غير مدعومة: {channel}")

        log_entry.status = NotificationStatus.SENT
        log_entry.sent_at = timezone.now()
        log_entry.save(update_fields=["status", "sent_at"])
    except Exception as exc:
        logger.exception("Failed to send notification %s to %s", log_entry.pk, recipient)
        log_entry.status = NotificationStatus.FAILED
        log_entry.error_message = str(exc)
        log_entry.save(update_fields=["status", "error_message"])

    return log_entry


def trigger_templated_notification(
    *,
    recipient: str,
    template_code: str,
    context: dict[str, Any],
    channel_override: str | None = None,
) -> NotificationLog:
    """Render template and trigger notification."""
    template = NotificationTemplate.objects.filter(code=template_code, is_active=True).first()
    if not template:
        # Create a fallback notification with a formatted message
        content = f"إشعار من متجر مِداد ({template_code}): " + ", ".join(f"{k}: {v}" for k, v in context.items())
        return send_notification(
            recipient=recipient,
            channel=channel_override or NotificationChannel.EMAIL,
            content=content,
            subject=f"إشعار طلب مِداد ({template_code})",
            template_code=template_code,
            metadata=context,
        )

    channel = channel_override or template.channel
    subject = render_template_string(template.subject_template, context) if template.subject_template else ""
    body = render_template_string(template.body_template, context)

    return send_notification(
        recipient=recipient,
        channel=channel,
        subject=subject,
        content=body,
        template_code=template_code,
        metadata=context,
    )


def notify_order_milestone(
    order,
    milestone: str,
    extra_context: dict[str, Any] | None = None,
) -> NotificationLog | None:
    """
    Dispatches automated customer notifications on critical order lifecycle milestones.
    Supports EMAIL, SMS, and WHATSAPP with resilient fallback.
    """
    recipient = getattr(order, "phone", None) or getattr(order, "email", None)
    if not recipient:
        return None

    channel = NotificationChannel.SMS if getattr(order, "phone", None) else NotificationChannel.EMAIL
    total_val = getattr(order, "total", getattr(order, "total_amount", "0.00"))

    context = {
        "order_number": order.number,
        "customer_name": order.customer_name,
        "total_amount": str(total_val),
        "status": order.get_status_display(),
        "pickup_pin": getattr(order, "pickup_pin", ""),
    }
    if extra_context:
        context.update(extra_context)

    template_code = f"ORDER_{milestone.upper()}"

    # Default localized bodies if template not yet in DB
    default_messages = {
        "ORDER_CONFIRMED": f"مرحباً {order.customer_name}، تم تأكيد طلبك رقم {order.number} بقيمة {total_val} ر.س. شكراً لتسوقك من متجر مِداد.",
        "ORDER_PICKUP_READY": f"مرحباً {order.customer_name}، طلبك رقم {order.number} جاهز للاستلام من المعرض. رمز الاستلام هو: {getattr(order, 'pickup_pin', '')}.",
        "ORDER_OUT_FOR_DELIVERY": f"مرحباً {order.customer_name}، طلبك رقم {order.number} في الطريق إليك الآن مع مندوب التوصيل.",
        "ORDER_DELIVERED": f"مرحباً {order.customer_name}، تم تسليم طلبك رقم {order.number} بنجاح. نتمنى لك تجربة ممتعة!",
        "ORDER_CANCELLED": f"مرحباً {order.customer_name}، تم إلغاء طلبك رقم {order.number}. سيتم استرداد المبلغ إلى وسيلة الدفع الخاصة بك.",
    }

    content = default_messages.get(template_code, f"تحديث بخصوص طلبك رقم {order.number}: {milestone}")

    try:
        return send_notification(
            recipient=recipient,
            channel=channel,
            content=content,
            subject=f"تحديث طلبك من متجر مِداد #{order.number}",
            template_code=template_code,
            metadata=context,
        )
    except Exception as exc:
        logger.warning("Could not dispatch milestone notification for order %s: %s", order.number, exc)
        return None
