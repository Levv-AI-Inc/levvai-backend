"""Tenant packs: a tenant's whole configuration as files.

    tenants/
      _default/tenant.toml     the general configuration any company starts from
      clt/tenant.toml          Community Living Toronto's skin
      clt/seed/*.toml          its sample data

``tenant.toml`` holds values only: the tenant's name and domains, its skin,
which parts are on, its words, its roles and menus, its teams, worker types,
requirements and rules. Applying a pack writes those values into the tenant's
schema; nothing in the product reads a pack at run time.
"""

import tomllib
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.tenancy.catalog import DEFAULT_TERMS, MENU_ITEMS, MODULES
from apps.tenancy.models import AccessRole, PolicySetting, Term, TenantModule, TenantProfile


class PackError(Exception):
    pass


def pack_dir(name):
    path = Path(settings.TENANT_PACKS_DIR) / name
    if not (path / "tenant.toml").exists():
        raise PackError(f"No tenant pack at {path}")
    return path


def load_pack(name):
    path = pack_dir(name)
    with open(path / "tenant.toml", "rb") as handle:
        pack = tomllib.load(handle)
    pack["_path"] = path
    pack["_name"] = name
    return pack


def load_seed(pack, file_name):
    path = pack["_path"] / "seed" / file_name
    if not path.exists():
        return {}
    with open(path, "rb") as handle:
        return tomllib.load(handle)


def validate(pack):
    problems = []
    for key in pack.get("modules", {}):
        if key not in MODULES:
            problems.append(f"modules: unknown part '{key}'")
    for key in pack.get("terms", {}):
        if key not in DEFAULT_TERMS:
            problems.append(f"terms: unknown word '{key}'")
    for role in pack.get("roles", []):
        for entry in role.get("menu", []):
            if entry.get("key") not in MENU_ITEMS:
                problems.append(f"roles.{role.get('base_role')}: unknown menu item '{entry.get('key')}'")
    if problems:
        raise PackError("; ".join(problems))


@transaction.atomic
def apply_config(pack):
    """Write a pack's values into the current schema. Safe to run again."""
    from apps.people.models import Team
    from apps.policies.models import WorkflowRequirement
    from apps.workforce.models import WorkerType

    validate(pack)
    profile_values = pack.get("profile", {})
    profile = TenantProfile.objects.order_by("id").first() or TenantProfile(display_name=pack["tenant"]["name"])
    for field, value in profile_values.items():
        setattr(profile, field, value)
    profile.display_name = profile_values.get("display_name", pack["tenant"]["name"])
    profile.pack = pack["_name"]
    profile.pack_applied_at = timezone.now()
    profile.save()

    for key in MODULES:
        enabled = bool(pack.get("modules", {}).get(key, False))
        TenantModule.objects.update_or_create(key=key, defaults={"enabled": enabled})

    Term.objects.exclude(key__in=pack.get("terms", {}).keys()).delete()
    for key, (singular, plural) in pack.get("terms", {}).items():
        Term.objects.update_or_create(key=key, defaults={"singular": singular, "plural": plural})

    for role in pack.get("roles", []):
        AccessRole.objects.update_or_create(
            base_role=role["base_role"],
            defaults={
                "name": role["name"],
                "description": role.get("description", ""),
                "permissions": role.get("permissions", {}),
                "fields": role.get("fields", {}),
                "menu": role.get("menu", []),
                "home_actions": role.get("home_actions", []),
            },
        )

    for order, rule in enumerate(pack.get("policies", [])):
        row, created = PolicySetting.objects.get_or_create(
            key=rule["key"],
            defaults={"group": rule["group"], "label": rule["label"], "value": rule.get("value")},
        )
        row.group = rule["group"]
        row.label = rule["label"]
        row.description = rule.get("description", "")
        row.unit = rule.get("unit", "")
        row.sort_order = order
        if created or pack.get("_reset_values"):
            row.value = rule.get("value")
        row.save()

    for team in pack.get("teams", []):
        Team.objects.update_or_create(
            key=team["key"],
            defaults={
                "name": team["name"],
                "any_member_can_act": team.get("any_member_can_act", True),
                "timezone": team.get("timezone", profile.timezone),
                "hours": team.get("hours", {}),
            },
        )

    for order, worker_type in enumerate(pack.get("worker_types", [])):
        WorkerType.objects.update_or_create(
            key=worker_type["key"],
            defaults={
                "name": worker_type["name"],
                "is_own_staff": worker_type.get("own_staff", True),
                "shift_list": worker_type.get("shift_list"),
                "sort_order": order,
            },
        )

    for order, requirement in enumerate(pack.get("requirements", [])):
        WorkflowRequirement.objects.update_or_create(
            code=requirement["code"],
            defaults={
                "name": requirement["name"],
                "description": requirement.get("description", ""),
                "default_owner": requirement.get("owner", WorkflowRequirement.OWNER_WORKER),
                "kind": requirement.get("kind", WorkflowRequirement.KIND_DOCUMENT),
                "is_qualification": requirement.get("qualification", False),
                "needed_to_clear": requirement.get("needed_to_clear", False),
                "expires": requirement.get("expires", False),
                "task_for_worker_types": requirement.get("task_for", []),
                "sort_order": order,
                "is_active": True,
            },
        )
    return profile


def drop_tenant(tenant):
    """Delete a tenant and drop its schema.

    Tenant-schema tables point at the tenant row (audit events), so the rows
    are deleted first, with the tenant's schema on the search path, and the
    schema is dropped after. django-tenants' own delete drops the schema first
    and then cannot find those tables.
    """
    from django.db import connection, models

    schema = tenant.schema_name
    if schema == "public":
        raise PackError("The public schema is never dropped.")
    connection.set_tenant(tenant)
    try:
        models.Model.delete(tenant)
    finally:
        connection.set_schema_to_public()
    with connection.cursor() as cursor:
        cursor.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
