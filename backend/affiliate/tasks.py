from celery import shared_task
from .models import FeedSource, FeedSyncRun
from .services import FeedImportError, sync_feed_source


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def sync_feed_source_task(self, source_id: int):
    try:
        source = FeedSource.objects.select_related("store").get(pk=source_id, enabled=True)
        return sync_feed_source(source)
    except FeedSource.DoesNotExist:
        return {"status": "skipped", "reason": "source_disabled_or_missing"}
    except FeedImportError as exc:
        return {"status": FeedSyncRun.Status.FAILED, "error": str(exc)}
    except Exception as exc:
        if self.request.retries >= self.max_retries:
            return {"status": FeedSyncRun.Status.FAILED, "error": "affiliate_feed_sync_failed"}
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


@shared_task
def sync_active_feeds():
    results = []
    for source_id in FeedSource.objects.filter(enabled=True, store__is_active=True).values_list("id", flat=True):
        results.append(sync_feed_source_task.delay(source_id).id)
    return {"queued": len(results), "task_ids": results}
