from django.db import migrations, models


def move_user_content_type(apps, schema_editor):
    ContentType = apps.get_model("contenttypes", "ContentType")
    ContentType.objects.using(schema_editor.connection.alias).filter(
        app_label="auth", model="user"
    ).update(app_label="users")


class Migration(migrations.Migration):
    dependencies = [("users", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="user",
            name="display_name",
            field=models.CharField("Имя для отображения", max_length=150, blank=True),
        ),
        migrations.RunPython(move_user_content_type, migrations.RunPython.noop),
    ]
