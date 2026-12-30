"""Run the shift clock (timeouts, reminders, At risk, Not filled) for every
tenant that uses Shift cover. Meant for Cloud Scheduler, every minute.
The shift pages also run it before they read."""

from django.core.management.base import BaseCommand
from django.db import connection
from django_tenants.utils import schema_context

from apps.tenants.models import Tenant


class Command(BaseCommand):
    help = "Run due shift moves for every tenant with Shift cover on."

    def handle(self, *args, **options):
        from apps.shifts.clock import run_due
        from apps.tenancy.services import module_enabled

        for tenant in Tenant.objects.exclude(schema_name="public"):
            with schema_context(tenant.schema_name):
                connection.set_tenant(tenant)
                if module_enabled("shift_cover"):
                    moved = run_due()
                    self.stdout.write(f"{tenant.schema_name}: {moved} moves")
