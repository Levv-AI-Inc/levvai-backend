"""Write a pack's configuration into an existing tenant: words, parts, roles,
menus, teams, worker types, requirements and new rules. Values an
administrator has changed are kept unless --reset-values is given.

    manage.py apply_tenant_pack clt
"""

from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django_tenants.utils import schema_context

from apps.tenancy.packs import PackError, apply_config, load_pack
from apps.tenants.models import Tenant


class Command(BaseCommand):
    help = "Apply tenants/<pack>/tenant.toml to its tenant."

    def add_arguments(self, parser):
        parser.add_argument("pack")
        parser.add_argument("--schema", help="Apply to this schema instead of the pack's own.")
        parser.add_argument("--reset-values", action="store_true", help="Put every rule back to the pack's value.")

    def handle(self, *args, **options):
        try:
            pack = load_pack(options["pack"])
        except PackError as exc:
            raise CommandError(str(exc))
        schema = options.get("schema") or pack["tenant"]["schema"]
        tenant = Tenant.objects.filter(schema_name=schema).first()
        if tenant is None or schema == "public":
            raise CommandError(f"No tenant with schema {schema}.")
        with schema_context(schema):
            connection.set_tenant(tenant)
            pack["_reset_values"] = options["reset_values"]
            apply_config(pack)
        self.stdout.write(self.style.SUCCESS(f"Applied {pack['_name']} to {schema}."))
