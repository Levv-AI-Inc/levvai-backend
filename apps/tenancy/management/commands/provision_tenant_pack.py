"""Create (or reset) a tenant from its pack, apply its configuration and load
its sample data.

    manage.py provision_tenant_pack clt            # create if missing, then seed
    manage.py provision_tenant_pack clt --reset    # drop and rebuild: back to the start of the story
    manage.py provision_tenant_pack clt --no-seed  # configuration only
"""

from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django_tenants.utils import schema_context

from apps.tenancy.packs import PackError, apply_config, drop_tenant, load_pack
from apps.tenants.models import Domain, Tenant


class Command(BaseCommand):
    help = "Create or reset a tenant from tenants/<pack>/ and load its sample data."

    def add_arguments(self, parser):
        parser.add_argument("pack")
        parser.add_argument("--reset", action="store_true", help="Drop the tenant's schema and build it again.")
        parser.add_argument("--no-seed", action="store_true", help="Apply the configuration only.")
        parser.add_argument("--anchor", help="The story's 'now', e.g. 2027-01-14T11:52. Defaults to the current time.")
        parser.add_argument("--password", help="Password for every sample account. Defaults to the pack's.")
        parser.add_argument("--domain", action="append", default=[], help="An extra domain for the tenant.")

    def handle(self, *args, **options):
        try:
            pack = load_pack(options["pack"])
        except PackError as exc:
            raise CommandError(str(exc))
        spec = pack["tenant"]
        schema = spec["schema"]
        if schema == "public":
            raise CommandError("A pack cannot target the public schema.")

        tenant = Tenant.objects.filter(schema_name=schema).first()
        if tenant and options["reset"]:
            self.stdout.write(f"Dropping schema {schema}...")
            drop_tenant(tenant)
            tenant = None
        if tenant is None:
            self.stdout.write(f"Creating tenant {spec['name']} ({schema})...")
            tenant = Tenant(schema_name=schema, name=spec["name"])
            tenant.save()  # creates the schema and runs the tenant migrations
        domains = list(dict.fromkeys(spec.get("domains", []) + options["domain"]))
        for index, domain in enumerate(domains):
            Domain.objects.update_or_create(domain=domain, defaults={"tenant": tenant, "is_primary": index == 0})

        with schema_context(schema):
            connection.set_tenant(tenant)
            pack["_reset_values"] = options["reset"]
            apply_config(pack)
            self.stdout.write(self.style.SUCCESS(f"Applied the {pack['_name']} configuration."))
            if options["no_seed"]:
                return
            from apps.tenancy.seeding import seed_pack

            if not options["reset"] and _has_data():
                raise CommandError("The tenant already has sample data. Use --reset to start the story again.")
            ctx = seed_pack(pack, anchor=options.get("anchor"), password=options.get("password"))
            self._report(pack, ctx, domains)

    def _report(self, pack, ctx, domains):
        self.stdout.write(self.style.SUCCESS(f"Loaded the sample day, anchored at {ctx.anchor:%a %b %d %Y %H:%M}."))
        self.stdout.write(f"Domains: {', '.join(domains)}")
        self.stdout.write(f"Every sample account's password: {ctx.password}")
        for line in pack.get("seed", {}).get("accounts", []):
            self.stdout.write(f"  {line}")
        for worker, token in ctx.invites:
            self.stdout.write(f"  Invite for {worker.full_name}: /worker/join/{token}")


def _has_data():
    from apps.shifts.models import Shift

    return Shift.objects.exists()
