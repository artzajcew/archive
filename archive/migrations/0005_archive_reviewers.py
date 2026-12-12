from django.db import migrations


def create_reviewers_group(apps, schema_editor):
    database = schema_editor.connection.alias
    ContentType = apps.get_model("contenttypes", "ContentType")
    Permission = apps.get_model("auth", "Permission")
    Group = apps.get_model("auth", "Group")

    content_type, _ = ContentType.objects.using(database).get_or_create(
        app_label="archive", model="archivefile"
    )
    permission, _ = Permission.objects.using(database).get_or_create(
        content_type=content_type,
        codename="review_archivefile",
        defaults={"name": "Может проверять файлы архива"},
    )
    group, _ = Group.objects.using(database).get_or_create(name="Проверяющие архива")
    group.permissions.add(permission)


class Migration(migrations.Migration):
    dependencies = [
        ("archive", "0004_alter_archivefile_options_alter_folder_options_and_more"),
    ]

    operations = [
        migrations.RunPython(create_reviewers_group, migrations.RunPython.noop),
    ]
