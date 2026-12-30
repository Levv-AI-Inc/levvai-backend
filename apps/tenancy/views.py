from django.db import connection, transaction
from django_tenants.utils import get_public_schema_name
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import activity_for, record_activity, serialize_activity
from apps.people.services import get_team, team_hours_label, team_is_open
from apps.tenancy.access import COMPANY_ONLY, IsTenantViewer, viewer_for
from apps.tenancy.catalog import DEFAULT_TERMS, FIELD_GROUPS, MENU_ITEMS, MENU_SECTIONS, MODULES, RESOURCES, SIDE_WORKER
from apps.tenancy.models import AccessRole, PolicySetting, TenantModule
from apps.tenancy.services import enabled_modules, get_profile, module_label, policy, term, terms


def _tenant_block(request):
    profile = get_profile()
    tenant = getattr(request, "tenant", None)
    if not profile:
        return {"name": getattr(tenant, "name", "Levv"), "skin": "default", "configured": False}
    return {
        "name": profile.display_name,
        "short_mark": profile.short_mark,
        "tagline": profile.tagline,
        "primary_color": profile.primary_color,
        "logo_url": profile.logo_url,
        "skin": profile.skin,
        "locale": profile.locale,
        "timezone": profile.timezone,
        "currency": profile.currency,
        "configured": True,
    }


def _modules():
    rows = {row.key: row.enabled for row in TenantModule.objects.all()}
    return [
        {
            "key": key,
            "name": spec["name"],
            "label": module_label(key),
            "adds": spec["adds"],
            "settings": spec["settings"],
            "enabled": rows.get(key, False),
        }
        for key, spec in MODULES.items()
    ]


def resolve_menu(role, modules):
    """PNL-7, CMP-17. The role's items, kept only when a module they need is on."""
    if role is None or not role.menu:
        return None
    sections = []
    by_key = {}
    for entry in role.menu:
        spec = MENU_ITEMS.get(entry.get("key"))
        if not spec:
            continue
        needed = spec.get("modules") or []
        if needed and not modules.intersection(needed):
            continue
        label = entry.get("label")
        if not label:
            label = term(spec["label_term"], plural=spec.get("plural", False)) if spec.get("label_term") else spec["label"]
        section_key = entry.get("section", spec["section"])
        if section_key not in by_key:
            by_key[section_key] = {"key": section_key, "label": MENU_SECTIONS.get(section_key, section_key), "items": []}
            sections.append(by_key[section_key])
        by_key[section_key]["items"].append(
            {"key": entry["key"], "label": label, "href": entry.get("href", spec["href"]), "icon": spec["icon"]}
        )
    return sections


class TenantConfigView(APIView):
    """The tenant's skin, words and parts; for a signed-in person, also their
    menu, their Home buttons and what they may see."""

    permission_classes = [AllowAny]

    def get(self, request):
        if connection.schema_name == get_public_schema_name():
            # The shared schema has no tenant tables: the plain Levv look.
            words = {key: {"singular": s, "plural": p} for key, (s, p) in DEFAULT_TERMS.items()}
            return Response({"tenant": {"name": "Levv", "skin": "default", "configured": False}, "terms": words})
        payload = {"tenant": _tenant_block(request), "terms": terms()}
        viewer = viewer_for(request)
        if viewer is None:
            return Response(payload)
        modules = enabled_modules()
        payload["modules"] = _modules()
        team = get_team(policy("routing.owner_team"))
        payload["team"] = (
            {"key": team.key, "name": team.name, "open": team_is_open(team), "hours": team_hours_label(team)} if team else None
        )
        payload["viewer"] = {
            "side": viewer.side,
            "role": viewer.role,
            "role_name": viewer.role_name,
            "is_admin": viewer.is_admin,
            "is_levv_staff": bool(request.user.is_superuser),
            "supplier_id": viewer.supplier_id,
            "worker_id": viewer.worker_id,
            "site_ids": sorted(viewer.site_ids),
            "permissions": {r: {"scope": viewer.scope(r), "actions": [a for a in ("view", "create", "change", "decide", "close") if viewer.can(r, a)]} for r in RESOURCES},
            "sees": {f: viewer.sees(f) for f in FIELD_GROUPS},
        }
        if viewer.side != SIDE_WORKER:
            role = viewer.access_role
            payload["menu"] = resolve_menu(role, modules)
            actions = [a for a in (role.home_actions if role else []) if a != "request_shift" or "shift_cover" in modules]
            payload["home_actions"] = actions
            if viewer.supplier_id:
                from apps.masterdata.models import Supplier

                supplier = Supplier.objects.filter(pk=viewer.supplier_id).first()
                payload["supplier"] = {"id": viewer.supplier_id, "name": supplier.name if supplier else ""}
        return Response(payload)


class ModulesView(APIView):
    """CMP-16. Only Levv's own team switches a part; administrators can read."""

    permission_classes = [IsAuthenticated, IsTenantViewer]
    allowed_sides = COMPANY_ONLY

    def get(self, request):
        viewer = viewer_for(request)
        if not (viewer.is_admin or request.user.is_superuser):
            return Response({"detail": "No access."}, status=status.HTTP_403_FORBIDDEN)
        return Response({"can_change": request.user.is_superuser, "modules": _modules()})

    @transaction.atomic
    def patch(self, request):
        if not request.user.is_superuser:
            return Response({"detail": "Only Levv's team can switch a part on or off."}, status=status.HTTP_403_FORBIDDEN)
        changes = request.data.get("modules") or {}
        for key, enabled in changes.items():
            if key not in MODULES:
                return Response({"detail": f"Unknown part: {key}"}, status=status.HTTP_400_BAD_REQUEST)
            row, _ = TenantModule.objects.get_or_create(key=key)
            if row.enabled != bool(enabled):
                row.enabled = bool(enabled)
                row.updated_by = request.user
                row.save()
                record_activity(row, "module_switched", f"{MODULES[key]['name']} switched {'on' if enabled else 'off'}.", actor=request.user)
        return Response({"can_change": True, "modules": _modules()})


POLICY_GROUP_LABELS = {
    "shift_cover": ("Shift cover", "shift_cover"),
    "routing": ("Who is asked, and how", "shift_cover"),
    "clear_to_work": ("Clear to work", "onboarding"),
    "supplier_invoices": ("Supplier invoices", "supplier_invoices"),
}


class PoliciesView(APIView):
    """POL-23. The limits, grouped by the part they belong to. Groups for parts
    that are off are not listed; one line names them."""

    permission_classes = [IsAuthenticated, IsTenantViewer]
    allowed_sides = COMPANY_ONLY

    def _payload(self):
        modules = enabled_modules()
        groups, hidden = [], []
        for group_key, (label, module) in POLICY_GROUP_LABELS.items():
            rows = PolicySetting.objects.filter(group=group_key)
            if not rows.exists():
                continue
            if module not in modules:
                hidden.append(module_label(module))
                continue
            name = label if group_key == "routing" else module_label(module)
            groups.append(
                {
                    "key": group_key,
                    "label": name,
                    "settings": [
                        {
                            "key": row.key,
                            "label": row.label,
                            "description": row.description,
                            "unit": row.unit,
                            "value": row.value,
                            "updated_at": row.updated_at,
                            "history": [serialize_activity(e) for e in activity_for(row).order_by("-timestamp")[:5]],
                        }
                        for row in rows
                    ],
                }
            )
        parts_off = [module_label(key) for key in MODULES if key not in modules]
        return {"groups": groups, "parts_off": parts_off}

    def get(self, request):
        return Response(self._payload())

    @transaction.atomic
    def patch(self, request):
        viewer = viewer_for(request)
        if not viewer.is_admin:
            return Response({"detail": "Only an administrator can change a limit."}, status=status.HTTP_403_FORBIDDEN)
        for key, value in (request.data.get("values") or {}).items():
            row = PolicySetting.objects.filter(key=key).first()
            if row is None:
                return Response({"detail": f"Unknown rule: {key}"}, status=status.HTTP_400_BAD_REQUEST)
            if isinstance(row.value, bool):
                value = bool(value)
            elif isinstance(row.value, (int, float)):
                try:
                    value = type(row.value)(value)
                except (TypeError, ValueError):
                    return Response({"detail": f"{row.label}: give a number."}, status=status.HTTP_400_BAD_REQUEST)
                if value < 0:
                    return Response({"detail": f"{row.label}: give a number of zero or more."}, status=status.HTTP_400_BAD_REQUEST)
            if value != row.value:
                old = row.value
                row.value = value
                row.updated_by = request.user
                row.save()
                record_activity(row, "policy_changed", f"{row.label}: {old} to {value}.", actor=request.user, changes={"old": old, "new": value})
        return Response(self._payload())


class RolesView(APIView):
    """PPL-08, PPL-30. The company's roles and what each covers (read only on 14 Jan)."""

    permission_classes = [IsAuthenticated, IsTenantViewer]
    allowed_sides = COMPANY_ONLY

    def get(self, request):
        viewer = viewer_for(request)
        if not viewer.is_admin:
            return Response({"detail": "No access."}, status=status.HTTP_403_FORBIDDEN)
        return Response(
            [
                {
                    "base_role": role.base_role,
                    "name": role.name,
                    "description": role.description,
                    "permissions": role.permissions,
                    "fields": role.fields,
                    "menu": [entry.get("label") or entry.get("key") for entry in role.menu],
                }
                for role in AccessRole.objects.all()
            ]
        )
