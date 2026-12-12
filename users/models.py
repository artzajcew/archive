from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    display_name = models.CharField("Имя для отображения", max_length=150, blank=True)

    REQUIRED_FIELDS = ["email", "display_name"]

    class Meta(AbstractUser.Meta):
        # Сохраняем таблицу и связи, созданные прежней моделью Django.
        db_table = "auth_user"

    def __str__(self):
        return self.display_name or self.username
