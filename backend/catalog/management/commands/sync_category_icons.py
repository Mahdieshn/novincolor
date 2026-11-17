from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from catalog.icons import ensure_icon
from catalog.models import Category


class Command(BaseCommand):
    help = "Download only icons currently selected by categories into media storage."

    def handle(self, *args, **options):
        names = Category.objects.exclude(icon="").order_by("icon").values_list("icon", flat=True).distinct()
        failed = []
        for name in names:
            try:
                ensure_icon(name)
                self.stdout.write(f"Ready: {name}")
            except ValidationError as exc:
                failed.append(name)
                self.stderr.write(f"{name}: {' '.join(exc.messages)}")
        if failed:
            raise CommandError(f"Could not fetch {len(failed)} icon(s). Run again to retry.")
