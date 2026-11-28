from __future__ import annotations
import logging
from typing import Any
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from core.http_client import post_json
from .models import NotificationLog, NotificationTemplate, NotificationChannel, NotificationStatus

logger = logging.getLogger(__name__)


def _allow_mock() -> bool:
    return bool(getattr(settings, "ALLOW_MOCK_INTEGRATIONS", settings.DEBUG))


def _dispatch_sms(recipient: str, content: str) -> None:
    sms_api_url = getattr(settings, "SMS_GATEWAY_URL", "")
    sms_token = getattr(settings, "SMS_GATEWAY_TOKEN", "")
    if not sms_api_url:
        if not _allow_mock():
            raise RuntimeError("لم تُضبط خدمة الرسائل النصية (SMS_GATEWAY_URL)")
        logger.info("[DEV MOCK SMS] to=%s: %s", recipient, content)
        return

    headers = {"Authorization": f"Bearer {sms_token}"} if sms_token else {}
    post_json(sms_api_url, {"to": recipient, "message": content}, headers=headers, timeout=10)


def _dispatch_whatsapp(recipient: str, content: str) -> None:
    wa_token = getattr(settings, "WHATSAPP_API_TOKEN", "")
    wa_phone_id = getattr(settings, "WHATSAPP_PHONE_NUMBER_ID", "")
    if not wa_token or not wa_phone_id:
        if not _allow_mock():
            raise RuntimeError("لم تُضبط بيانات WhatsApp Cloud API")
        logger.info("[DEV MOCK WHATSAPP] to=%s: %s", recipient, content)
        return

    version = getattr(settings, "WHATSAPP_API_VERSION", "v20.0")
    url = f"https://graph.facebook.com/{version}/{wa_phone_id}/messages"
    post_json(
        url,
        {
            "messaging_product": "whatsapp",
            "to": recipient.lstrip("+"),
            "type": "text",
            "text": {"body": content},
        },
        headers={"Authorization": f"Bearer {wa_token}"},
        timeout=10,
    )


def _dispatch_push(recipient: str, subject: str, content: str) -> None:
    push_url = getattr(settings, "PUSH_GATEWAY_URL", "")
    push_token = getattr(settings, "PUSH_GATEWAY_TOKEN", "")
    if not push_url:
        if not _allow_mock():
            raise RuntimeError("لم تُضبط خدمة إشعارات الدفع (PUSH_GATEWAY_URL)")
        logger.info("[DEV MOCK PUSH] to=%s: %s", recipient, content)
        return

    headers = {"Authorization": f"Bearer {push_token}"} if push_token else {}
    post_json(push_url, {"to": recipient, "title": subject or "رَوْنَق", "body": content}, headers=headers, timeout=10)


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
                subject=subject or "إشعار من منصة رَوْنَق",
                message=content,
                from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@rawnaq.sa"),
                recipient_list=[recipient],
                fail_silently=False,
            )
        elif channel == NotificationChannel.SMS:
            _dispatch_sms(recipient, content)
        elif channel == NotificationChannel.WHATSAPP:
            _dispatch_whatsapp(recipient, content)
        elif channel == NotificationChannel.PUSH:
            _dispatch_push(recipient, subject, content)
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
        content = f"إشعار من منصة رَوْنَق ({template_code}): " + ", ".join(f"{k}: {v}" for k, v in context.items())
        return send_notification(
            recipient=recipient,
            channel=channel_override or NotificationChannel.EMAIL,
            content=content,
            subject=f"إشعار رَوْنَق ({template_code})",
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
