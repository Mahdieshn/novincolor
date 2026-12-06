"""Cancel orders that were never paid and give their stock back.

    manage.py expire_orders              # orders waiting for payment for more than 60 minutes
    manage.py expire_orders --minutes 30

Run it from cron or a systemd timer every 10-15 minutes. An order is left alone if a
payment attempt started recently, so a shopper who is still at the bank is not cancelled.
"""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from orders.checkout import UNPAID_ORDER_EXPIRY_MINUTES, cancel_order
from orders.models import Order


class Command(BaseCommand):
    help = "Cancel unpaid orders older than N minutes and release their stock."

    def add_arguments(self, parser):
        parser.add_argument("--minutes", type=int, default=UNPAID_ORDER_EXPIRY_MINUTES)

    def handle(self, minutes, **options):
        cutoff = timezone.now() - timedelta(minutes=minutes)
        stale = Order.objects.filter(status=Order.Status.PENDING_PAYMENT, created_at__lt=cutoff).exclude(
            payments__created_at__gte=cutoff
        )
        done = 0
        for order in stale.distinct():
            try:
                cancel_order(order)
                done += 1
            except ValueError:  # paid a moment ago
                continue
        self.stdout.write(f"Cancelled {done} unpaid order(s).")
