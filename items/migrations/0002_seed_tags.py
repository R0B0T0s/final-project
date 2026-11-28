from django.db import migrations

TAGS = ["Electronics", "Bags", "Keys", "Clothing", "Wallet", "Other"]


def add_tags(apps, schema_editor):
    Tag = apps.get_model("items", "Tag")
    for name in TAGS:
        Tag.objects.get_or_create(name=name)


def remove_tags(apps, schema_editor):
    Tag = apps.get_model("items", "Tag")
    Tag.objects.filter(name__in=TAGS).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("items", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(add_tags, remove_tags),
    ]
