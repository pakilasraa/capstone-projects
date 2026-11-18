from django.db import transaction
from django.utils import timezone

from docrequests.models import RequestNumberSequence


def allocate_request_number():
    """Return the next DR-YYYY-##### number for the current local year.

    The counter row is locked so two students submitting together cannot
    receive the same number.
    """
    year = timezone.localdate().year
    with transaction.atomic():
        RequestNumberSequence.objects.get_or_create(year=year, defaults={"last_number": 0})
        sequence = RequestNumberSequence.objects.select_for_update().get(year=year)
        sequence.last_number += 1
        sequence.save(update_fields=["last_number"])
        return f"DR-{year}-{sequence.last_number:05d}"
