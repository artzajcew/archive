import re
from email import policy
from email.parser import BytesParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from django.contrib.auth.models import Group
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import User


class AccountTests(TestCase):
    def test_register_login_and_profile(self):
        password = "Jupiter-with-7-rings"
        self.assertRedirects(
            self.client.post(reverse("archive:register"), {
                "username": "reader",
                "display_name": "Читатель",
                "email": "reader@example.test",
                "password1": password,
                "password2": password,
            }),
            reverse("archive:register_done"),
        )
        profile = reverse("archive:profile")
        self.assertRedirects(self.client.get(profile), f"{reverse('login')}?next={profile}")
        self.assertRedirects(
            self.client.post(reverse("login"), {"username": "reader", "password": password}),
            reverse("archive:list"),
        )
        self.assertRedirects(self.client.post(profile, {
            "display_name": "Новое имя",
            "email": "new@example.test",
            "username": "someone-else",
        }), profile)
        user = User.objects.get(username="reader")
        self.assertEqual(user.display_name, "Новое имя")
        self.assertEqual(user.email, "new@example.test")

    def test_password_change_and_reset_using_file_email(self):
        old = "Jupiter-with-7-rings"
        changed = "Another-planet-26"
        restored = "Saturn-has-many-49"
        user = User.objects.create_user("reader", "reader@example.test", old)
        self.client.force_login(user)
        self.assertRedirects(self.client.post(reverse("password_change"), {
            "old_password": old,
            "new_password1": changed,
            "new_password2": changed,
        }), reverse("password_change_done"))
        self.client.logout()

        with TemporaryDirectory() as directory, override_settings(
            EMAIL_BACKEND="django.core.mail.backends.filebased.EmailBackend",
            EMAIL_FILE_PATH=directory,
        ):
            self.assertRedirects(
                self.client.post(reverse("password_reset"), {"email": user.email}),
                reverse("password_reset_done"),
            )
            message, = Path(directory).iterdir()
            email = BytesParser(policy=policy.default).parsebytes(message.read_bytes())
            url = re.search(r"http://testserver/accounts/reset/\S+", email.get_content()).group()
        response = self.client.get(urlsplit(url).path)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(self.client.post(response.url, {
            "new_password1": restored,
            "new_password2": restored,
        }), reverse("password_reset_complete"))
        self.assertTrue(self.client.login(username=user.username, password=restored))

    def test_review_permission_is_granted_by_group(self):
        user = User.objects.create_user("reviewer")
        self.assertFalse(user.has_perm("archive.review_archivefile"))
        user.groups.add(Group.objects.get(name="Проверяющие архива"))
        user = User.objects.get(pk=user.pk)
        self.assertTrue(user.has_perm("archive.review_archivefile"))
