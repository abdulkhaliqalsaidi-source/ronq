"""Shared helpers for safely probing Celery broker reachability without blocking HTTP workers."""
from __future__ import annotations

import socket
from urllib.parse import urlsplit

from django.conf import settings


def is_celery_broker_available(timeout: float = 0.2) -> bool:
    """Return True if eager execution is enabled or the configured broker accepts TCP connections."""
    if getattr(settings, "CELERY_TASK_ALWAYS_EAGER", False):
        return True

    broker_url = str(getattr(settings, "CELERY_BROKER_URL", "") or "").strip()
    if not broker_url:
        return False
    if broker_url.startswith("memory://"):
        return True

    parsed = urlsplit(broker_url)
    if parsed.scheme not in {"redis", "rediss", "amqp", "amqps"}:
        return True

    host = parsed.hostname
    if not host:
        return False

    default_port = 5671 if parsed.scheme == "amqps" else (5672 if parsed.scheme == "amqp" else 6379)
    port = parsed.port or default_port

    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False
