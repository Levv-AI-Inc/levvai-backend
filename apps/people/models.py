"""People at the company beyond their sign-in: the sites a user covers, and
the teams that act together (PPL-11, PPL-14, PPL-32).

Memberships live in the shared schema, so rows here point at them by id.
"""

from django.db import models


class MembershipSite(models.Model):
    """PPL-11. A user's sites: one primary, and any more. The primary is also
    kept on ``Membership.site_id`` for the rest of the product."""

    membership_id = models.PositiveBigIntegerField(db_index=True)
    user_id = models.PositiveBigIntegerField(db_index=True)
    site = models.ForeignKey("masterdata.Site", on_delete=models.CASCADE, related_name="membership_sites")
    is_primary = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["membership_id", "site"], name="people_membership_site_unique"),
        ]
        ordering = ["-is_primary", "site__name"]

    def __str__(self):
        return f"{self.membership_id} -> {self.site_id}{' (primary)' if self.is_primary else ''}"


class Team(models.Model):
    """PPL-14, PPL-32. A group that acts as one, with the hours it works.

    ``hours`` maps a weekday (mon..sun) to [start, end] in 24h local time, or
    null when the team is closed all day.
    """

    key = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=255)
    any_member_can_act = models.BooleanField(default=True)
    timezone = models.CharField(max_length=64, default="UTC")
    hours = models.JSONField(default=dict, blank=True)

    def __str__(self):
        return self.name


class TeamMember(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="members")
    membership_id = models.PositiveBigIntegerField(db_index=True)
    user_id = models.PositiveBigIntegerField(db_index=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["team", "membership_id"], name="people_team_member_unique"),
        ]

    def __str__(self):
        return f"{self.team_id}: {self.membership_id}"
