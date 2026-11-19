from celery import shared_task
import logging
from typing import Any
from .services import send_notification as sync_send_notification
from .services import trigger_templated_notification as sync_trigger_templated

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_notification_async(
    self,
    recipient: str,
    channel: str,
    content: str,
    subject: str = "",
    template_code: str | None = None,
    metadata: dict[str, Any] | None = None,
):
    """Celery task to send notifications in the background with retry."""
    try:
        log_entry = sync_send_notification(
            recipient=recipient,
            channel=channel,
            content=content,
            subject=subject,
            template_code=template_code,
            metadata=metadata,
        )
        return log_entry.pk
    except Exception as exc:
        logger.error("Error in send_notification_async: %s", exc)
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def trigger_templated_notification_async(
    self,
    recipient: str,
    template_code: str,
    context: dict[str, Any],
    channel_override: str | None = None,
):
    """Celery task to trigger templated notifications asynchronously."""
    try:
        log_entry = sync_trigger_templated(
            recipient=recipient,
            template_code=template_code,
            context=context,
            channel_override=channel_override,
        )
        return log_entry.pk
    except Exception as exc:
        logger.error("Error in trigger_templated_notification_async: %s", exc)
        raise self.retry(exc=exc)
