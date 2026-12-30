"""One record for each person who works shifts, whoever they work for.

A supplier's worker and the company's own staff are the same record with a
type and a "works for" (WKR-24). Proofs, onboarding tasks, the hours they are
booked for and their concerns hang off it.
"""

from django.db import models


class WorkerType(models.Model):
    """WKR-24. The company's own list of worker types.

    ``shift_list`` puts the type in the lists a scheduler sees for a shift:
    1 is asked first (a float team), 2 next (other staff). Empty for a
    supplier's workers, who are reached through their supplier.
    """

    key = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=128)
    is_own_staff = models.BooleanField(default=True)
    shift_list = models.PositiveSmallIntegerField(null=True, blank=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.name


class Worker(models.Model):
    STATUS_ONBOARDING = "onboarding"
    STATUS_ACTIVE = "active"
    STATUS_OFFBOARDING = "offboarding"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = [
        (STATUS_ONBOARDING, "Onboarding"),
        (STATUS_ACTIVE, "Active"),
        (STATUS_OFFBOARDING, "Offboarding"),
        (STATUS_CLOSED, "Closed"),
    ]

    # WKR-28. Only for a supplier's worker.
    CLEAR_ONBOARDING = "onboarding"
    CLEAR_CLEARED = "cleared"
    CLEAR_NOT_CLEARED = "not_cleared"
    CLEAR_CHOICES = [
        (CLEAR_ONBOARDING, "Onboarding"),
        (CLEAR_CLEARED, "Cleared"),
        (CLEAR_NOT_CLEARED, "Not cleared"),
    ]

    # Where an onboarding worker is in being cleared (WFL-40's steps).
    STAGE_INVITED = "invited"
    STAGE_TASKS = "tasks"
    STAGE_WITH_SUPPLIER = "with_supplier"
    STAGE_FINAL_YES = "final_yes"
    STAGE_DONE = "done"
    STAGE_CHOICES = [
        (STAGE_INVITED, "Invited"),
        (STAGE_TASKS, "Doing their tasks"),
        (STAGE_WITH_SUPPLIER, "With the supplier to confirm"),
        (STAGE_FINAL_YES, "With the company for the final yes"),
        (STAGE_DONE, "Done"),
    ]

    number = models.CharField(max_length=32, unique=True)
    first_name = models.CharField(max_length=128)
    middle_name = models.CharField(max_length=128, blank=True)
    last_name = models.CharField(max_length=128)
    date_of_birth = models.DateField(null=True, blank=True)
    email = models.EmailField(blank=True)
    mobile = models.CharField(max_length=32, blank=True)
    address = models.CharField(max_length=500, blank=True)
    emergency_contact = models.CharField(max_length=255, blank=True)

    worker_type = models.ForeignKey(WorkerType, on_delete=models.PROTECT, related_name="workers")
    # Works for: the supplier for a supplier's worker; empty means the company.
    supplier = models.ForeignKey(
        "masterdata.Supplier", null=True, blank=True, on_delete=models.PROTECT, related_name="shift_workers"
    )
    supplier_ref = models.CharField(max_length=64, blank=True)
    role = models.ForeignKey("masterdata.RoleDefinition", null=True, blank=True, on_delete=models.SET_NULL)
    home_site = models.ForeignKey("masterdata.Site", null=True, blank=True, on_delete=models.SET_NULL)

    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_ACTIVE, db_index=True)
    clear_status = models.CharField(max_length=16, choices=CLEAR_CHOICES, blank=True, db_index=True)
    clear_status_at = models.DateTimeField(null=True, blank=True)
    # The company-side reason. A supplier never sees a reason that came from
    # another supplier (WKR-28).
    clear_reason = models.CharField(max_length=500, blank=True)
    cleared_until = models.DateField(null=True, blank=True)
    cleared_by_label = models.CharField(max_length=255, blank=True)
    onboarding_stage = models.CharField(max_length=16, choices=STAGE_CHOICES, blank=True)
    onboarding_note = models.CharField(max_length=500, blank=True)
    onboarding_submitted_at = models.DateTimeField(null=True, blank=True)
    supplier_confirmed_at = models.DateTimeField(null=True, blank=True)
    supplier_confirmed_by_label = models.CharField(max_length=255, blank=True)

    # WKR-31, own staff: contracted hours in one pay period.
    contracted_hours = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)

    user_id = models.PositiveBigIntegerField(null=True, blank=True, db_index=True)
    # INT-25 (staged): the HR system's reference once the person is sent.
    hr_reference = models.CharField(max_length=64, blank=True)
    hr_sent_at = models.DateTimeField(null=True, blank=True)
    # WKR-30. A likely match the scheduling team is asked to confirm.
    possible_duplicate_of = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="possible_duplicates"
    )
    source = models.CharField(max_length=32, blank=True)  # supplier, staff_file, seed
    left_on = models.DateField(null=True, blank=True)
    added_by_user_id = models.PositiveBigIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["last_name", "first_name", "id"]
        indexes = [models.Index(fields=["last_name", "first_name", "date_of_birth"])]

    @property
    def full_name(self):
        return " ".join(part for part in [self.first_name, self.last_name] if part)

    @property
    def short_name(self):
        return f"{self.first_name} {self.last_name[:1]}." if self.last_name else self.first_name

    @property
    def is_own_staff(self):
        return self.supplier_id is None

    def __str__(self):
        return f"{self.number} {self.full_name}"


class WorkerSupplierLink(models.Model):
    """WKR-30. Every supplier a person has come through. One person keeps one
    record whichever supplier adds them."""

    worker = models.ForeignKey(Worker, on_delete=models.CASCADE, related_name="supplier_links")
    supplier = models.ForeignKey("masterdata.Supplier", on_delete=models.CASCADE, related_name="worker_links")
    supplier_ref = models.CharField(max_length=64, blank=True)
    added_by_user_id = models.PositiveBigIntegerField(null=True, blank=True)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["worker", "supplier"], name="workforce_worker_supplier_unique")]


class WorkerProof(models.Model):
    """WKR-18, WKR-26, WKR-32. One thing a worker holds, with the date it runs
    to. A supplier's worker uploads it and the supplier confirms it; own staff's
    arrive with the staff file."""

    SOURCE_WORKER = "worker"
    SOURCE_SUPPLIER = "supplier"
    SOURCE_LOADED = "loaded"
    SOURCE_CHOICES = [
        (SOURCE_WORKER, "Uploaded by the worker"),
        (SOURCE_SUPPLIER, "Entered by the supplier"),
        (SOURCE_LOADED, "Loaded from the staff file"),
    ]

    worker = models.ForeignKey(Worker, on_delete=models.CASCADE, related_name="proofs")
    requirement = models.ForeignKey("policies.WorkflowRequirement", on_delete=models.PROTECT, related_name="proofs")
    file = models.FileField(upload_to="proofs/%Y/%m/", blank=True)
    file_name = models.CharField(max_length=255, blank=True)
    issued_on = models.DateField(null=True, blank=True)
    valid_until = models.DateField(null=True, blank=True)
    source = models.CharField(max_length=16, choices=SOURCE_CHOICES, default=SOURCE_WORKER)
    uploaded_by_label = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(null=True, blank=True)
    confirmed_by_label = models.CharField(max_length=255, blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    sent_back_reason = models.CharField(max_length=500, blank=True)
    # A renewed proof replaces the old one; the old one is kept, not deleted.
    replaced_by = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["requirement__sort_order", "-uploaded_at", "id"]

    def __str__(self):
        return f"{self.worker_id}: {self.requirement_id} until {self.valid_until}"


class OnboardingTask(models.Model):
    """ONB-17. One task on a new worker's list, built from what their type
    needs (the requirement library), so the company changes it without code."""

    STATUS_TODO = "todo"
    STATUS_DONE = "done"
    STATUS_SENT_BACK = "sent_back"
    STATUS_CHOICES = [(STATUS_TODO, "To do"), (STATUS_DONE, "Done"), (STATUS_SENT_BACK, "Sent back")]

    worker = models.ForeignKey(Worker, on_delete=models.CASCADE, related_name="onboarding_tasks")
    requirement = models.ForeignKey("policies.WorkflowRequirement", on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_TODO)
    done_at = models.DateTimeField(null=True, blank=True)
    data = models.JSONField(default=dict, blank=True)
    sent_back_reason = models.CharField(max_length=500, blank=True)
    supplier_checked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["requirement__sort_order", "id"]
        constraints = [
            models.UniqueConstraint(fields=["worker", "requirement"], name="workforce_onboarding_task_unique")
        ]


class SiteKnowledge(models.Model):
    """WKR-27. Whether the person was oriented at a site. Shift counts are
    worked out from shifts, never typed."""

    worker = models.ForeignKey(Worker, on_delete=models.CASCADE, related_name="site_knowledge")
    site = models.ForeignKey("masterdata.Site", on_delete=models.CASCADE, related_name="+")
    oriented_on = models.DateField(null=True, blank=True)
    oriented_by_label = models.CharField(max_length=255, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["worker", "site"], name="workforce_site_knowledge_unique")]


class ScheduleBlock(models.Model):
    """WKR-31. Time a person is already booked: loaded from the time system,
    or written by Levv when it fills a shift. Whether someone is free, and
    their hours in a pay period, are worked out from these."""

    SOURCE_TIME_SYSTEM = "time_system"
    SOURCE_LEVV = "levv"
    SOURCE_CHOICES = [(SOURCE_TIME_SYSTEM, "Time system"), (SOURCE_LEVV, "Filled in Levv")]

    worker = models.ForeignKey(Worker, on_delete=models.CASCADE, related_name="schedule")
    starts_at = models.DateTimeField(db_index=True)
    ends_at = models.DateTimeField()
    hours = models.DecimalField(max_digits=5, decimal_places=2)
    site = models.ForeignKey("masterdata.Site", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    source = models.CharField(max_length=16, choices=SOURCE_CHOICES, default=SOURCE_TIME_SYSTEM)
    # The Levv shift behind a block (shifts.Shift). Kept as an id: shifts
    # depend on workers, not the other way round.
    shift_id = models.PositiveBigIntegerField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["starts_at"]


class TimeOff(models.Model):
    worker = models.ForeignKey(Worker, on_delete=models.CASCADE, related_name="time_off")
    starts_on = models.DateField()
    ends_on = models.DateField()
    approved = models.BooleanField(default=True)
    note = models.CharField(max_length=255, blank=True)


class PerformanceConcern(models.Model):
    """WKR-29. A concern about a supplier's worker. At the company's limit the
    person is Not cleared through every supplier."""

    worker = models.ForeignKey(Worker, on_delete=models.CASCADE, related_name="concerns")
    occurred_on = models.DateField()
    site = models.ForeignKey("masterdata.Site", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    what_happened = models.TextField()
    serious = models.BooleanField(default=False)
    supplier = models.ForeignKey("masterdata.Supplier", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    recorded_by_user_id = models.PositiveBigIntegerField(null=True, blank=True)
    recorded_by_label = models.CharField(max_length=255, blank=True)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-occurred_on", "-id"]
