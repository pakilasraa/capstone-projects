from django.db import migrations, models


def backfill_requirement_labels(apps, schema_editor):
    RequestAttachment = apps.get_model("docrequests", "RequestAttachment")
    for attachment in RequestAttachment.objects.select_related("requirement").iterator():
        if attachment.requirement_id and not attachment.requirement_label:
            attachment.requirement_label = attachment.requirement.description
            attachment.save(update_fields=["requirement_label"])


class Migration(migrations.Migration):
    dependencies = [
        ("docrequests", "0002_attachment_requirement_and_events"),
        ("catalog", "0003_documentrequirement_is_active"),
    ]

    operations = [
        migrations.AddField(
            model_name="requestattachment",
            name="requirement_label",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.RunPython(backfill_requirement_labels, migrations.RunPython.noop),
    ]
