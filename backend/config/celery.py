import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("jarir")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

app.conf.beat_schedule = {
    "release-expired-stock-reservations": {
        "task": "orders.tasks.release_expired_stock_reservations",
        "schedule": 300.0,
    },
    "detect-abandoned-carts": {
        "task": "orders.tasks.detect_abandoned_carts_and_notify",
        "schedule": 1800.0,
    },
    "update-currency-rates-daily": {
        "task": "core.tasks.update_currency_rates",
        "schedule": crontab(hour=6, minute=0),
    },
}


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f"Request: {self.request!r}")
