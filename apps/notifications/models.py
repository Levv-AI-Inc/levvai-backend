from django.db import models


class Notification(models.Model):
    """HOME-06. One message for one person, in Levv and by email.

    A recipient is a user (company user, supplier contact or worker with a
    sign-in). A worker who has no sign-in yet is told by email only, so
    ``user_id`` may be empty when ``email`` is set.
    """

    user_id = models.PositiveBigIntegerField(null=True, blank=True, db_index=True)
    email = models.EmailField(blank=True)
    title = models.CharField(max_length=255)
    body = models.TextField(blank=True)
    link = models.CharField(max_length=500, blank=True)
    record_type = models.CharField(max_length=64, blank=True)
    record_id = models.CharField(max_length=64, blank=True)
    # A short key for the kind of event, for tests and filtering.
    event = models.CharField(max_length=64, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    emailed_at = models.DateTimeField(null=True, blank=True)
    # INT-24. Shown on screen, never sent: there is no text provider yet.
    text_message = models.CharField(max_length=320, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["user_id", "read_at"])]

    def __str__(self):
        return f"{self.user_id or self.email}: {self.title}"
