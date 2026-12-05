from django.apps import AppConfig
from pillow_heif import register_heif_opener


class CoreConfig(AppConfig):
    name = "core"

    def ready(self):
        register_heif_opener()
