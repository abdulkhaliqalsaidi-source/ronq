import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("jarir")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

app.conf.beat_schedule = {
    "update-currency-rates-daily": {
        "task": "core.tasks.update_currency_rates",
        "schedule": crontab(hour=6, minute=0),
    },
    "sync-authorized-affiliate-feeds-daily": {
        "task": "affiliate.tasks.sync_active_feeds",
        "schedule": crontab(hour=3, minute=0),
    },
    "run-scheduled-seo-audit": {
        "task": "seo.tasks.run_scheduled_seo_audit",
        "schedule": crontab(hour=2, minute=30),
    },
    "sync-seo-external-metrics": {
        "task": "seo.tasks.sync_seo_external_metrics_task",
        "schedule": crontab(hour=4, minute=15),
    },
}


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f"Request: {self.request!r}")
