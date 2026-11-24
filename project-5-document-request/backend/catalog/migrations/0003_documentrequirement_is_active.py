from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0002_seed_document_types"),
    ]

    operations = [
        migrations.AddField(
            model_name="documentrequirement",
            name="is_active",
            field=models.BooleanField(default=True),
        ),
    ]
