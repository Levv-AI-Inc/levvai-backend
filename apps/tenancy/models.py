"""A tenant's configuration: its skin, the parts of Levv it uses, its words,
its access roles and its rules. One row set per tenant schema, written by a
tenant pack (``tenants/<pack>/tenant.toml``) and changed in Settings.
"""

from django.conf import settings
from django.db import models

from apps.accounts.models import Membership


class TenantProfile(models.Model):
    """CMP-02, CMP-15. One row per schema: the company's name, mark and skin."""

    display_name = models.CharField(max_length=255)
    short_mark = models.CharField(max_length=8, blank=True)
    tagline = models.CharField(max_length=255, blank=True)
    primary_color = models.CharField(max_length=16, blank=True)
    logo_url = models.CharField(max_length=500, blank=True)
    # The front end's skin key: ``src/tenants/<skin>/``. Unknown keys fall back
    # to the default skin.
    skin = models.CharField(max_length=64, default="default")
    locale = models.CharField(max_length=16, default="en-US")
    timezone = models.CharField(max_length=64, default="UTC")
    currency = models.CharField(max_length=3, default="USD")
    pack = models.CharField(max_length=64, blank=True)
    pack_applied_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.display_name


class TenantModule(models.Model):
    """CMP-16. A part of Levv, On or Off for this company."""

    key = models.CharField(max_length=64, unique=True)
    enabled = models.BooleanField(default=False)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.key}: {'on' if self.enabled else 'off'}"


class Term(models.Model):
    """CUS-13. A built-in word replaced with the company's own."""

    key = models.CharField(max_length=64, unique=True)
    singular = models.CharField(max_length=128)
    plural = models.CharField(max_length=128)

    def __str__(self):
        return f"{self.key} = {self.singular}"


class AccessRole(models.Model):
    """PPL-08, PPL-30, PNL-7. The company's name and permissions for one of
    the product's membership roles, and the menu that role sees."""

    base_role = models.CharField(max_length=32, choices=Membership.ROLE_CHOICES, unique=True)
    name = models.CharField(max_length=128)
    description = models.CharField(max_length=500, blank=True)
    # {"shifts": {"scope": "sites", "actions": ["view", "create"]}, ...}
    permissions = models.JSONField(default=dict, blank=True)
    # {"rates": false, "hours": false, "answers": false, "documents": false}
    fields = models.JSONField(default=dict, blank=True)
    # [{"key": "shifts", "label": "Requests"}, {"key": "workers"}]
    menu = models.JSONField(default=list, blank=True)
    # Buttons on Home (HOME-12): ["request_shift", ...]
    home_actions = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.name} ({self.base_role})"


class PolicySetting(models.Model):
    """POL-21, POL-22, POL-23. A number or choice that drives what Levv does."""

    key = models.CharField(max_length=128, unique=True)
    group = models.CharField(max_length=64)
    label = models.CharField(max_length=255)
    description = models.CharField(max_length=500, blank=True)
    unit = models.CharField(max_length=32, blank=True)
    value = models.JSONField(null=True, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["group", "sort_order", "id"]

    def __str__(self):
        return f"{self.key} = {self.value}"


class NumberSequence(models.Model):
    """SOC-11. Hands out each record's Levv number, never reused."""

    prefix = models.CharField(max_length=16)
    year = models.PositiveIntegerField(null=True, blank=True)
    last_value = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["prefix", "year"], name="tenancy_number_sequence_unique"),
        ]

    def __str__(self):
        return f"{self.prefix}-{self.year or ''}: {self.last_value}"
