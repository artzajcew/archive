from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import ArchiveFile, Folder

User = get_user_model()


class ArchiveTests(TestCase):
    def test_logout_redirects_to_home(self):
        user = User.objects.create_user("user", password="pass12345")
        self.client.force_login(user)

        response = self.client.post(reverse("logout"))

        self.assertRedirects(response, "/")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_user_sees_only_own_files(self):
        first = User.objects.create_user("first", password="pass12345")
        second = User.objects.create_user("second", password="pass12345")
        folder = Folder.objects.create(owner=first, name="Документы")
        ArchiveFile.objects.create(owner=first, folder=folder, title="Мой файл", file="a.txt")
        ArchiveFile.objects.create(owner=second, title="Чужой файл", file="b.txt")

        self.client.force_login(first)
        response = self.client.get(reverse("archive:list"))

        self.assertContains(response, "Мой файл")
        self.assertNotContains(response, "Чужой файл")

    def test_pagination_preserves_filter_and_sort(self):
        user = User.objects.create_user("owner")
        self.client.force_login(user)
        for number in range(7):
            ArchiveFile.objects.create(owner=user, title=f"Report {number}", file="a.txt")
        ArchiveFile.objects.create(owner=user, title="Other", file="b.txt")

        response = self.client.get(reverse("archive:list"), {"q": "Report", "sort": "title"})
        self.assertEqual(len(response.context["files"]), 6)
        self.assertContains(response, "?q=Report&amp;sort=title&amp;page=2")
        response = self.client.get(
            reverse("archive:list"), {"q": "Report", "sort": "title", "page": 2}
        )
        self.assertEqual([item.title for item in response.context["files"]], ["Report 6"])

    def test_file_changes_and_download_require_ownership(self):
        owner = User.objects.create_user("owner")
        other = User.objects.create_user("other")
        self.client.force_login(owner)
        response = self.client.post(
            reverse("archive:create"),
            {"title": "My file", "file": SimpleUploadedFile("test.txt", b"private")},
        )
        self.assertRedirects(response, reverse("archive:list"))
        item = ArchiveFile.objects.get(title="My file")
        self.assertEqual(item.owner, owner)
        edit = reverse("archive:edit", args=[item.slug])
        delete = reverse("archive:delete", args=[item.slug])
        self.assertRedirects(self.client.post(edit, {"title": "Updated"}), item.get_absolute_url())
        self.assertEqual(b"".join(self.client.get(item.file.url).streaming_content), b"private")
        self.assertEqual(self.client.get(delete).status_code, 405)

        self.client.force_login(other)
        for url in (item.get_absolute_url(), edit, item.file.url):
            self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(edit, {"title": "Other"}).status_code, 404)
        self.assertEqual(self.client.post(delete).status_code, 404)
        item.refresh_from_db()
        self.assertEqual(item.title, "Updated")

        self.client.logout()
        self.assertRedirects(self.client.get(item.file.url), f"{reverse('login')}?next={item.file.url}")

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.enterContext(override_settings(MEDIA_ROOT=directory.name))
