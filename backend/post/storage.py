from pathlib import Path

from django.conf import settings
from core.image_storage import WebPImageStorage


class PostImageStorage(WebPImageStorage):
    def __init__(self):
        super().__init__(
            location=Path(settings.MEDIA_ROOT) / "posts",
            base_url=f"{settings.MEDIA_URL.rstrip('/')}/posts/",
        )
