from django.db import migrations, models


def create_inventory_settings(apps, schema_editor):
    InventorySettings = apps.get_model("resell", "InventorySettings")
    Item = apps.get_model("resell", "Item")
    highest = Item.objects.aggregate(highest=models.Max("item_number"))["highest"]
    InventorySettings.objects.get_or_create(
        pk=1,
        defaults={"next_item_number": max(1001, (highest or 0) + 1)},
    )


class Migration(migrations.Migration):

    dependencies = [
        ("resell", "0012_photo_folders_by_day"),
    ]

    operations = [
        migrations.RunPython(create_inventory_settings, migrations.RunPython.noop),
    ]
