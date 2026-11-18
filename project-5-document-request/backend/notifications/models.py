from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Kind(models.TextChoices):
        STATUS_CHANGE = "status_change", "Status change"
        RELEASE_AVAILABLE = "release_available", "Release available"
        ASSIGNMENT = "assignment", "Assignment"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    request = models.ForeignKey(
        "docrequests.DocumentRequest",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    kind = models.CharField(max_length=32, choices=Kind.choices)
    title = models.CharField(max_length=150)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
