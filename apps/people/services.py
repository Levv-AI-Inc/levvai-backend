from datetime import datetime, time
from zoneinfo import ZoneInfo

from django.utils import timezone

from apps.accounts.models import Membership, User
from apps.people.models import MembershipSite, Team, TeamMember

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def get_team(key):
    return Team.objects.filter(key=key).first()


def _parse(value):
    hours, minutes = (int(part) for part in value.split(":"))
    if hours == 24:
        return time(23, 59, 59)
    return time(hours, minutes)


def team_is_open(team, at=None):
    """PPL-32. Whether the team works at this moment, in its own time zone."""
    if team is None:
        return True
    at = at or timezone.now()
    local = timezone.localtime(at, ZoneInfo(team.timezone))
    window = (team.hours or {}).get(WEEKDAYS[local.weekday()])
    if not window:
        return False
    start, end = _parse(window[0]), _parse(window[1])
    return start <= local.time() < end


def team_hours_label(team):
    if not team:
        return ""
    weekday = (team.hours or {}).get("mon")
    weekend = (team.hours or {}).get("sat")
    parts = []
    if weekday:
        parts.append(f"Monday to Friday {weekday[0]} to {weekday[1]}")
    if weekend:
        parts.append(f"weekends {weekend[0]} to {weekend[1]}")
    return ", ".join(parts)


def team_user_ids(team):
    if team is None:
        return []
    active = set(
        Membership.objects.filter(
            id__in=TeamMember.objects.filter(team=team).values_list("membership_id", flat=True),
            status=Membership.STATUS_ACTIVE,
            is_active=True,
        ).values_list("user_id", flat=True)
    )
    return sorted(active)


def is_team_member(team, user):
    return bool(team and user and TeamMember.objects.filter(team=team, user_id=user.id).exists())


def supervisor_user_ids(site_id, tenant_id):
    """CMP-14. A site's supervisors are read from user records, never typed."""
    membership_ids = MembershipSite.objects.filter(site_id=site_id).values_list("membership_id", flat=True)
    return list(
        Membership.objects.filter(
            id__in=list(membership_ids),
            tenant_id=tenant_id,
            role=Membership.ROLE_BUSINESS,
            status=Membership.STATUS_ACTIVE,
        ).values_list("user_id", flat=True)
    )


def display_name(user_id):
    user = User.objects.filter(id=user_id).first() if user_id else None
    if not user:
        return ""
    return f"{user.first_name} {user.last_name}".strip() or user.email


def short_name(user_id):
    user = User.objects.filter(id=user_id).first() if user_id else None
    if not user:
        return ""
    if user.first_name and user.last_name:
        return f"{user.first_name} {user.last_name}"
    return user.email


def site_ids_for_membership(membership):
    ids = list(MembershipSite.objects.filter(membership_id=membership.id).values_list("site_id", flat=True))
    if membership.site_id and membership.site_id not in ids:
        ids.insert(0, membership.site_id)
    return ids


def primary_site_id(membership):
    row = MembershipSite.objects.filter(membership_id=membership.id, is_primary=True).first()
    return row.site_id if row else membership.site_id


def local_dt(team_or_tz, day, hhmm):
    zone = ZoneInfo(team_or_tz) if isinstance(team_or_tz, str) else team_or_tz
    return datetime.combine(day, _parse(hhmm), tzinfo=zone)
