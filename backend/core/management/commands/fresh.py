"""Laravel-style `migrate:fresh --seed` for local development.

    manage.py fresh                      # drop every table, migrate, load demo data
    manage.py fresh --no-seed            # empty schema only
    manage.py fresh --import export.csv  # real catalog from a WooCommerce CSV instead of demo data
    manage.py fresh --admin 09120000000  # also create a dev superuser (password: admin)

Refuses to run unless DEBUG=True. Uploaded files in media/ are not deleted.
"""

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = "Drop all tables, re-run migrations and seed demo data (development only)."

    def add_arguments(self, parser):
        parser.add_argument("--no-seed", action="store_true", help="Do not load any data.")
        parser.add_argument("--import", dest="csv", metavar="CSV", help="Import this WooCommerce CSV instead of demo data.")
        parser.add_argument("--admin", metavar="PHONE", help="Create a superuser with this phone and password 'admin'.")
        parser.add_argument("--yes", action="store_true", help="Do not ask for confirmation.")

    def handle(self, no_seed, csv, admin, yes, **options):
        if not settings.DEBUG:
            raise CommandError("fresh only runs with DEBUG=True. Never use it on a server.")

        db = connection.settings_dict
        target = f"{db['ENGINE'].rsplit('.', 1)[-1]}: {db['NAME']}"
        if not yes:
            answer = input(f"This DELETES ALL DATA in {target}. Type 'yes' to continue: ")
            if answer.strip().lower() != "yes":
                raise CommandError("Cancelled.")

        self.drop_all_tables()
        call_command("migrate", verbosity=1)

        if admin:
            from accounts.models import User

            User.objects.create_superuser(admin, "admin")
            self.stdout.write(f"Dev superuser {admin} / admin")
        if not no_seed:
            if csv:
                call_command("import_woocommerce", csv)
            else:
                call_command("seed_demo")
        self.stdout.write(self.style.SUCCESS("Database is fresh."))

    def drop_all_tables(self):
        with connection.cursor() as cursor:
            tables = connection.introspection.table_names(cursor)
            if not tables:
                return
            if connection.vendor == "postgresql":
                names = ", ".join(connection.ops.quote_name(t) for t in tables)
                cursor.execute(f"DROP TABLE {names} CASCADE")
            elif connection.vendor == "sqlite":
                cursor.execute("PRAGMA foreign_keys = OFF")
                for table in tables:
                    cursor.execute(f"DROP TABLE {connection.ops.quote_name(table)}")
                cursor.execute("PRAGMA foreign_keys = ON")
            else:
                raise CommandError(f"Unsupported database: {connection.vendor}")
        self.stdout.write(f"Dropped {len(tables)} tables.")
