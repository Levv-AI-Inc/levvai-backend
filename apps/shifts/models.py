"""Shift cover: a request becomes shifts, and each shift is offered to own
staff or sent to suppliers until someone is coming.

``Shift.status`` is the one status everyone sees (SHF-07). ``Shift.stage``
says who has it now (SHF-42); it only moves inside Open.
"""

from django.db import models


class SiteProfile(models.Model):
    """CMP-14. What a site needs, added to the site record by Shift cover."""

    site = models.OneToOneField("masterdata.Site", on_delete=models.CASCADE, related_name="shift_profile")
    program_kind = models.CharField(max_length=64, blank=True)
    cost_center = models.ForeignKey(
        "masterdata.CostCenter", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    needs = models.ManyToManyField("policies.WorkflowRequirement", blank=True, related_name="+")
    # Goes to every worker booked there (the Data tab).
    standing_note = models.CharField(max_length=500, blank=True)
    ask_for = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"Shift profile: {self.site}"


class Shift(models.Model):
    STATUS_OPEN = "open"
    STATUS_FILLED = "filled"
    STATUS_WORKED = "worked"
    STATUS_INVOICED = "invoiced"
    STATUS_PAID = "paid"
    STATUS_CANCELLED = "cancelled"
    STATUS_NOT_FILLED = "not_filled"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_FILLED, "Filled"),
        (STATUS_WORKED, "Worked"),
        (STATUS_INVOICED, "Invoiced"),
        (STATUS_PAID, "Paid"),
        (STATUS_CANCELLED, "Cancelled"),
        (STATUS_NOT_FILLED, "Not filled"),
    ]

    STAGE_WITH_TEAM = "with_team"
    STAGE_ASKED_ONE = "asked_one"
    STAGE_OFFERED_ALL = "offered_all"
    STAGE_WITH_SUPPLIER = "with_supplier"
    STAGE_BACK_WITH_TEAM = "back_with_team"
    STAGE_DONE = "done"
    STAGE_CHOICES = [
        (STAGE_WITH_TEAM, "With the team"),
        (STAGE_ASKED_ONE, "A worker has been asked"),
        (STAGE_OFFERED_ALL, "Offered to all who fit"),
        (STAGE_WITH_SUPPLIER, "With a supplier"),
        (STAGE_BACK_WITH_TEAM, "Back with the team"),
        (STAGE_DONE, "Done"),
    ]

    REASON_CHOICES = [
        ("sick_call", "Sick call"),
        ("vacancy", "Vacancy"),
        ("extra_support", "Extra support"),
        ("training_cover", "Training cover"),
    ]

    FILLED_ASSIGNED = "assigned"
    FILLED_ACCEPTED = "accepted"
    FILLED_FROM_YES = "assigned_from_yes"
    FILLED_SUPPLIER = "supplier_offer"
    FILLED_CHOICES = [
        (FILLED_ASSIGNED, "Assigned"),
        (FILLED_ACCEPTED, "Accepted an offer"),
        (FILLED_FROM_YES, "Said yes to the all-staff offer"),
        (FILLED_SUPPLIER, "Offered by the supplier"),
    ]

    number = models.CharField(max_length=32, unique=True)
    # One request for two people makes two shifts with the same request key.
    request_key = models.CharField(max_length=32, db_index=True)
    site = models.ForeignKey("masterdata.Site", on_delete=models.PROTECT, related_name="shifts")
    cost_center = models.ForeignKey(
        "masterdata.CostCenter", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    role = models.ForeignKey("masterdata.RoleDefinition", on_delete=models.PROTECT, related_name="shifts")
    starts_at = models.DateTimeField(db_index=True)
    ends_at = models.DateTimeField()
    hours = models.DecimalField(max_digits=5, decimal_places=2)
    needs = models.ManyToManyField("policies.WorkflowRequirement", blank=True, related_name="+")
    named_worker = models.ForeignKey(
        "workforce.Worker", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    reason = models.CharField(max_length=32, choices=REASON_CHOICES, default="sick_call")
    # Never shown to a supplier (SHF-19).
    note = models.TextField(blank=True)
    requested_by_user_id = models.PositiveBigIntegerField(null=True, blank=True, db_index=True)
    requested_at = models.DateTimeField()

    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_OPEN, db_index=True)
    stage = models.CharField(max_length=16, choices=STAGE_CHOICES, default=STAGE_WITH_TEAM, db_index=True)
    stage_started_at = models.DateTimeField(null=True, blank=True)
    stage_deadline = models.DateTimeField(null=True, blank=True, db_index=True)
    stage_note = models.CharField(max_length=500, blank=True)
    # SHF-18: a shift nobody on the team has acted on yet is marked New.
    team_acted_at = models.DateTimeField(null=True, blank=True)
    # SHF-41: sent while the owner team was closed.
    after_hours = models.BooleanField(default=False)
    at_risk_notified_at = models.DateTimeField(null=True, blank=True)
    # The routing values the shift started with: it finishes on them (WFL-26).
    routing = models.JSONField(default=dict, blank=True)

    filled_worker = models.ForeignKey(
        "workforce.Worker", null=True, blank=True, on_delete=models.SET_NULL, related_name="filled_shifts"
    )
    filled_via = models.CharField(max_length=24, choices=FILLED_CHOICES, blank=True)
    filled_at = models.DateTimeField(null=True, blank=True)
    filled_by_label = models.CharField(max_length=255, blank=True)
    supplier = models.ForeignKey(
        "masterdata.Supplier", null=True, blank=True, on_delete=models.SET_NULL, related_name="filled_shifts"
    )
    agreement_line = models.ForeignKey(
        "masterdata.SupplierAgreementLine", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    cost = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    # INT-23 (staged): marked when a filled shift "goes" to the time system.
    time_system_sent_at = models.DateTimeField(null=True, blank=True)

    # SHF-27, SHF-29: approved hours from the time system.
    actual_start = models.DateTimeField(null=True, blank=True)
    actual_end = models.DateTimeField(null=True, blank=True)
    approved_hours = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    approved_by_label = models.CharField(max_length=255, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)

    cancelled_reason = models.CharField(max_length=500, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["starts_at", "id"]

    def __str__(self):
        return self.number


class ShiftOffer(models.Model):
    """SHF-13, SHF-37, SHF-38. An offer to one of the company's own staff."""

    KIND_ONE = "one"
    KIND_ALL = "all"
    KIND_CHOICES = [(KIND_ONE, "One person"), (KIND_ALL, "All who fit")]

    ANSWER_PENDING = "pending"
    ANSWER_ACCEPTED = "accepted"
    ANSWER_DECLINED = "declined"
    ANSWER_EXPIRED = "expired"
    ANSWER_GONE = "gone"
    ANSWER_WITHDRAWN = "withdrawn"
    ANSWER_CHOICES = [
        (ANSWER_PENDING, "Waiting"),
        (ANSWER_ACCEPTED, "Accepted"),
        (ANSWER_DECLINED, "Declined"),
        (ANSWER_EXPIRED, "No answer in time"),
        (ANSWER_GONE, "The shift was covered"),
        (ANSWER_WITHDRAWN, "Taken back"),
    ]

    shift = models.ForeignKey(Shift, on_delete=models.CASCADE, related_name="offers")
    worker = models.ForeignKey("workforce.Worker", on_delete=models.CASCADE, related_name="offers")
    kind = models.CharField(max_length=8, choices=KIND_CHOICES)
    sent_by_user_id = models.PositiveBigIntegerField(null=True, blank=True)
    sent_at = models.DateTimeField()
    answer_by = models.DateTimeField()
    opened_at = models.DateTimeField(null=True, blank=True)
    answer = models.CharField(max_length=16, choices=ANSWER_CHOICES, default=ANSWER_PENDING, db_index=True)
    answered_at = models.DateTimeField(null=True, blank=True)
    answered_by_phone = models.BooleanField(default=False)
    hours_after = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["sent_at", "id"]


class SupplierRequest(models.Model):
    """SHF-15 to SHF-22, SHF-50. A shift sent to one supplier."""

    STATUS_OPEN = "open"
    STATUS_FILLED = "filled"
    STATUS_GONE = "gone"
    STATUS_WITHDRAWN = "withdrawn"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Waiting for a person"),
        (STATUS_FILLED, "Filled by this supplier"),
        (STATUS_GONE, "Covered elsewhere"),
        (STATUS_WITHDRAWN, "Taken back"),
    ]

    shift = models.ForeignKey(Shift, on_delete=models.CASCADE, related_name="supplier_requests")
    supplier = models.ForeignKey("masterdata.Supplier", on_delete=models.CASCADE, related_name="shift_requests")
    sent_by_user_id = models.PositiveBigIntegerField(null=True, blank=True)
    sent_at = models.DateTimeField()
    remind_at = models.DateTimeField(null=True, blank=True)
    reminded_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_OPEN, db_index=True)
    # The named person the company asked the supplier for (SHF-34).
    asked_for = models.ForeignKey("workforce.Worker", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    offered_worker = models.ForeignKey(
        "workforce.Worker", null=True, blank=True, on_delete=models.SET_NULL, related_name="supplier_offers"
    )
    offered_by_label = models.CharField(max_length=255, blank=True)
    offered_at = models.DateTimeField(null=True, blank=True)
    # The four checks of the last offer, each with its result (SHF-21).
    checks = models.JSONField(default=list, blank=True)
    # SHF-24: the supplier took its person off, counted against it.
    dropped_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["sent_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["shift", "supplier"],
                condition=models.Q(status="open"),
                name="shifts_one_open_request_per_supplier",
            )
        ]
