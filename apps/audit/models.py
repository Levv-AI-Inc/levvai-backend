from django.conf import settings
from django.db import models


class AuditEvent(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE)
    action = models.CharField(max_length=64)
    object_type = models.CharField(max_length=128)
    object_id = models.CharField(max_length=64)
    payload_hash = models.CharField(max_length=64)
    timestamp = models.DateTimeField(auto_now_add=True)
    # SOC-02. What a person reads on a record's Activity: one plain sentence,
    # who or what made the move (a user, or "Levv"), and the old and new values.
    summary = models.TextField(blank=True)
    actor_label = models.CharField(max_length=255, blank=True)
    changes = models.JSONField(default=dict, blank=True)

    class Meta:
        indexes = [models.Index(fields=["object_type", "object_id", "timestamp"])]

    def __str__(self):
        return f"{self.action} {self.object_type} {self.object_id}"
