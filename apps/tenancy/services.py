"""Reading a tenant's configuration from anywhere in the product.

Product code asks questions in product words (``module_enabled("shift_cover")``,
``policy("routing.offer_one_minutes")``, ``term("supplier")``). It never asks
which tenant it is in.
"""

from zoneinfo import ZoneInfo

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.tenancy.catalog import DEFAULT_TERMS, MODULES
from apps.tenancy.models import NumberSequence, PolicySetting, Term, TenantModule, TenantProfile


def get_profile():
    return TenantProfile.objects.order_by("id").first()


def tenant_timezone():
    profile = get_profile()
    try:
        return ZoneInfo(profile.timezone) if profile else timezone.get_default_timezone()
    except Exception:  # an unknown zone name falls back to the server's
        return timezone.get_default_timezone()


def local_now(now=None):
    return timezone.localtime(now or timezone.now(), tenant_timezone())


def module_enabled(key):
    return TenantModule.objects.filter(key=key, enabled=True).exists()


def enabled_modules():
    return set(TenantModule.objects.filter(enabled=True).values_list("key", flat=True))


def terms():
    words = {key: {"singular": s, "plural": p} for key, (s, p) in DEFAULT_TERMS.items()}
    for row in Term.objects.all():
        words[row.key] = {"singular": row.singular, "plural": row.plural}
    return words


def term(key, plural=False):
    row = Term.objects.filter(key=key).first()
    if row:
        return row.plural if plural else row.singular
    singular, plural_word = DEFAULT_TERMS.get(key, (key, key))
    return plural_word if plural else singular


def module_label(key):
    word = MODULES.get(key, {}).get("term")
    return term(word) if word else MODULES.get(key, {}).get("name", key)


# Product defaults for every rule. A pack overrides the values it knows; any
# key missing in a tenant falls back to these.
POLICY_DEFAULTS = {
    "shift.at_risk_hours": 4,
    "shift.time_difference_minutes": 15,
    "shift.overtime_line_hours": 88,
    "shift.pay_period_days": 14,
    "shift.pay_period_anchor": "2027-01-04",
    "routing.owner_team": "scheduling",
    "routing.assign_above_days": 14,
    "routing.offer_one_minutes": 30,
    "routing.offer_all_minutes": 60,
    "routing.supplier_reminder_minutes": 15,
    "routing.after_hours": "usual_supplier",
    "clearance.concern_limit": 3,
    "clearance.serious_concern_limit": 1,
    "clearance.final_yes_enabled": True,
    "clearance.final_yes_team": "scheduling",
    "clearance.expiry_notice_days": 30,
    "clearance.invite_max_attempts": 5,
}


def policy(key, default=None):
    row = PolicySetting.objects.filter(key=key).first()
    if row is not None and row.value is not None:
        return row.value
    if default is not None:
        return default
    return POLICY_DEFAULTS.get(key)


def next_number(prefix, *, year=None, width=5):
    """SH-2027-00412 (with a year) or WK-01047 (without)."""
    with transaction.atomic():
        sequence, _ = NumberSequence.objects.select_for_update().get_or_create(prefix=prefix, year=year)
        NumberSequence.objects.filter(pk=sequence.pk).update(last_value=F("last_value") + 1)
        sequence.refresh_from_db()
    if year:
        return f"{prefix}-{year}-{sequence.last_value:0{width}d}"
    return f"{prefix}-{sequence.last_value:0{width}d}"


def reserve_number(prefix, value, *, year=None):
    """Seeds write their own numbers; keep the sequence ahead of them."""
    sequence, _ = NumberSequence.objects.get_or_create(prefix=prefix, year=year)
    if value > sequence.last_value:
        sequence.last_value = value
        sequence.save(update_fields=["last_value"])
