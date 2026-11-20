from django.utils import timezone

from .models import Notification


def notify(user, title, message, link=""):
    return Notification.objects.create(
        user=user,
        title=title,
        message=message,
        link=link,
    )


def mark_reviewed(instance, reviewer, status, notes=""):
    instance.status = status
    instance.reviewed_by = reviewer
    instance.review_notes = notes
    instance.reviewed_at = timezone.now()
    instance.save()
    return instance
