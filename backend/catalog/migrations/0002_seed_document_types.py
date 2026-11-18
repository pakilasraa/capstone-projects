from django.db import migrations


DOCUMENT_TYPES = [
    {
        "code": "COE",
        "name": "Certificate of Enrollment",
        "description": "Confirms that the student is enrolled for the current term.",
        "guidelines": (
            "Use this for scholarship or enrollment verification. "
            "Bring a valid school ID when claiming the released copy."
        ),
        "requirements": [
            ("Valid school ID", True, 1),
            ("Current registration form", True, 2),
        ],
    },
    {
        "code": "COG",
        "name": "Certificate of Grades",
        "description": "Lists the grades for a requested term.",
        "guidelines": (
            "State the term or school year in the purpose. "
            "This request does not change the official grade record."
        ),
        "requirements": [
            ("Valid school ID", True, 1),
            ("Term or school year covered by the request", True, 2),
        ],
    },
    {
        "code": "TOR",
        "name": "Transcript of Records",
        "description": "A request to process a transcript of records for release.",
        "guidelines": (
            "Use this when another school or an employer asks for a transcript. "
            "The records office prepares the copy. This system does not edit grades."
        ),
        "requirements": [
            ("Valid school ID", True, 1),
            ("Clearance or authorization required by the office", True, 2),
        ],
    },
]


def seed_document_types(apps, schema_editor):
    DocumentType = apps.get_model("catalog", "DocumentType")
    DocumentRequirement = apps.get_model("catalog", "DocumentRequirement")
    for item in DOCUMENT_TYPES:
        document_type, created = DocumentType.objects.get_or_create(
            code=item["code"],
            defaults={
                "name": item["name"],
                "description": item["description"],
                "guidelines": item["guidelines"],
                "is_active": True,
            },
        )
        if not created:
            continue
        for description, is_mandatory, sort_order in item["requirements"]:
            DocumentRequirement.objects.create(
                document_type=document_type,
                description=description,
                is_mandatory=is_mandatory,
                sort_order=sort_order,
            )


def remove_seed_document_types(apps, schema_editor):
    DocumentType = apps.get_model("catalog", "DocumentType")
    DocumentType.objects.filter(code__in=["COE", "COG", "TOR"]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_document_types, remove_seed_document_types),
    ]
