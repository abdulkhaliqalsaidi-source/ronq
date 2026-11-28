from django.conf import settings
from django.core.files.storage import FileSystemStorage
from pathlib import Path


class AffiliateFeedStorage(FileSystemStorage):
    """Keep partner feed exports outside the public media directory."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("base_url", None)
        super().__init__(*args, **kwargs)

    @property
    def location(self):
        # Resolve the root at access time so test overrides and runtime
        # configuration do not leak uploads into the developer workspace.
        return str(Path(settings.PROTECTED_MEDIA_ROOT) / "affiliate-feeds")


affiliate_feed_storage = AffiliateFeedStorage()
