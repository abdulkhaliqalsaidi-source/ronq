from __future__ import annotations

import logging
from typing import Any

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from core.http_client import HttpClientError, post_json
from notifications.models import NotificationChannel, NotificationLog, NotificationStatus
from seo.models import SeoAlert, SeoNotification, SeoScanRun, SeoSettings

logger = logging.getLogger(__name__)

SEVERITY_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def _should_dispatch_external(severity: str, min_severity: str) -> bool:
    return SEVERITY_ORDER.get(severity, 0) >= SEVERITY_ORDER.get(min_severity, 3)


def _send_telegram_message(*, bot_token: str, chat_id: str, text: str) -> None:
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    post_json(
        url,
        {"chat_id": chat_id, "text": text, "disable_web_page_preview": True},
        timeout=10,
    )


def dispatch_seo_notification(
    *,
    title: str,
    message: str,
    notification_type: str,
    severity: str = "medium",
    page_type: str = "",
    status_snapshot: str = "",
    alert: SeoAlert | None = None,
    scan_run: SeoScanRun | None = None,
) -> SeoNotification | None:
    """Create a dashboard SeoNotification and optionally dispatch Email/Telegram if configured & approved."""
    cfg = SeoSettings.get_solo()
    channels: list[str] = []

    notif: SeoNotification | None = None
    if cfg.notify_dashboard:
        notif = SeoNotification.objects.create(
            alert=alert,
            scan_run=scan_run,
            title=title[:255],
            message=message,
            notification_type=notification_type,
            severity=severity,
            page_type=page_type,
            status_snapshot=status_snapshot,
            channels_dispatched=["dashboard"],
        )
        channels.append("dashboard")

    if not _should_dispatch_external(severity, cfg.notify_min_severity):
        return notif

    if cfg.notify_email_enabled:
        recipients = [addr.strip() for addr in (cfg.notify_email_recipients or "").split(",") if "@" in addr]
        if recipients:
            email_configured = bool(getattr(settings, "EMAIL_HOST", "") or getattr(settings, "DEBUG", False))
            if email_configured:
                for recipient in recipients[:10]:
                    log = NotificationLog.objects.create(
                        recipient=recipient,
                        channel=NotificationChannel.EMAIL,
                        subject=f"[SEO {severity.upper()}] {title[:180]}",
                        content=message,
                        status=NotificationStatus.PENDING,
                        metadata={"alert_id": alert.pk if alert else None, "scan_id": scan_run.pk if scan_run else None},
                    )
                    try:
                        send_mail(
                            subject=log.subject,
                            message=message,
                            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@rawnaq.sa"),
                            recipient_list=[recipient],
                            fail_silently=False,
                        )
                        log.status = NotificationStatus.SENT
                        log.sent_at = timezone.now()
                        log.save(update_fields=["status", "sent_at"])
                        if "email" not in channels:
                            channels.append("email")
                    except Exception as exc:
                        log.status = NotificationStatus.FAILED
                        log.error_message = str(exc)[:500]
                        log.save(update_fields=["status", "error_message"])
                        logger.warning("SEO email alert failed for %s: %s", recipient, exc)

    if cfg.notify_telegram_enabled and cfg.telegram_bot_token and cfg.telegram_chat_id:
        telegram_text = f"[{severity.upper()}] {title}\n{message}"[:3500]
        try:
            _send_telegram_message(
                bot_token=cfg.telegram_bot_token.strip(),
                chat_id=cfg.telegram_chat_id.strip(),
                text=telegram_text,
            )
            channels.append("telegram")
        except HttpClientError as exc:
            logger.warning("SEO Telegram alert failed: %s", exc)

    if notif is not None and len(channels) > 1:
        notif.channels_dispatched = channels
        notif.save(update_fields=["channels_dispatched"])
    return notif
