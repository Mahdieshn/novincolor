import tempfile
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from xml.etree import ElementTree as ET
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .admin import CategoryAdminForm
from .icons import ensure_icon, normalize_icon_name, sanitize_svg
from .models import Category

SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M3 3h18"/></svg>'


@override_settings(ADMIN_GATE_ENABLED=False)
class CategoryIconTests(TestCase):
    def setUp(self):
        self.media = tempfile.TemporaryDirectory()
        self.addCleanup(self.media.cleanup)
        settings = override_settings(MEDIA_ROOT=self.media.name)
        settings.enable()
        self.addCleanup(settings.disable)

    @patch("catalog.icons.build_opener")
    def test_download_is_cached_and_api_returns_local_file(self, opener):
        response = opener.return_value.open.return_value.__enter__.return_value
        response.read.return_value = SVG
        first = ensure_icon("spray-can")
        self.assertEqual(ensure_icon("spray-can"), first)
        opener.return_value.open.assert_called_once()
        self.assertEqual(first, "/media/catalog-icons/spray-can.svg")
        category = Category.objects.create(name="اسپری", slug="spray", icon="spray-can")
        category.name = "ابزار"
        category.save()
        data = self.client.get("/api/categories/").json()[0]
        self.assertEqual(data["icon"], "spray-can")
        self.assertEqual(data["icon_url"], first)

    @patch("catalog.admin.ensure_icon", return_value="/media/catalog-icons/telescope.svg")
    def test_form_accepts_icons_outside_old_list_and_downloads_on_save(self, fetch):
        form = CategoryAdminForm(data={"name": "جدید", "slug": "new", "sort_order": 0, "icon": " Telescope "})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().icon, "telescope")
        fetch.assert_called_once_with("telescope")

    @patch("catalog.admin.ensure_icon", side_effect=ValidationError("آیکون پیدا نشد"))
    def test_download_failure_is_a_form_error(self, fetch):
        form = CategoryAdminForm(data={"name": "جدید", "slug": "new", "sort_order": 0, "icon": "missing"})
        self.assertFalse(form.is_valid())
        self.assertIn("icon", form.errors)

    @patch("catalog.admin.ensure_icon")
    def test_blank_icon_removes_selection_without_download(self, fetch):
        form = CategoryAdminForm(data={"name": "جدید", "slug": "new", "sort_order": 0, "icon": ""})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().icon, "")
        self.assertIsNone(self.client.get("/api/categories/").json()[0]["icon_url"])
        fetch.assert_not_called()

    def test_invalid_names_and_unsafe_svg_are_rejected(self):
        for name in ("../car", "https://example.com/icon", "car.svg", "a/b", "a" * 81):
            with self.subTest(name=name), self.assertRaises(ValidationError):
                normalize_icon_name(name)
        for data in (b'<svg><script>alert(1)</script></svg>', b'<!DOCTYPE svg><svg/>', b'bad', b'<svg><path stroke="url(https://example.com)"/></svg>', b'x' * 65537):
            with self.subTest(data=data[:60]), self.assertRaises(ValidationError):
                sanitize_svg(data)
        self.assertIn(b"Lucide", sanitize_svg(SVG))

    def test_generated_svg_is_valid_xml_and_preserves_license(self):
        root = ET.fromstring(sanitize_svg(SVG))
        license_text = Path(__file__).with_name("lucide-LICENSE.txt").read_text(encoding="utf-8")
        self.assertEqual(root.find("{http://www.w3.org/2000/svg}metadata").text, f"Lucide Icons\n{license_text}")
        self.assertIsNotNone(root.find("{http://www.w3.org/2000/svg}path"))

    @patch("catalog.icons.build_opener")
    def test_cached_legacy_svg_is_repaired_without_download(self, opener):
        license_text = Path(__file__).with_name("lucide-LICENSE.txt").read_text(encoding="utf-8")
        legacy = f"<!-- Lucide Icons\n{license_text}\n-->\n".encode() + SVG
        path = "catalog-icons/droplets.svg"
        default_storage.save(path, ContentFile(legacy))
        with self.assertRaises(ET.ParseError):
            ET.fromstring(legacy)
        self.assertEqual(ensure_icon("droplets"), f"/media/{path}")
        with default_storage.open(path, "rb") as repaired:
            root = ET.fromstring(repaired.read())
        self.assertIsNotNone(root.find("{http://www.w3.org/2000/svg}path"))
        opener.assert_not_called()

    @patch("catalog.icons.build_opener")
    def test_not_found_and_network_errors_are_readable(self, opener):
        for error in (HTTPError("url", 404, "missing", {}, None), URLError("offline")):
            opener.return_value.open.side_effect = error
            with self.assertRaises(ValidationError):
                ensure_icon("missing")

    @patch("catalog.admin.ensure_icon", return_value="/media/catalog-icons/telescope.svg")
    def test_endpoint_requires_permission_post_and_csrf(self, fetch):
        url = reverse("admin:catalog_category_fetch_icon")
        self.assertEqual(self.client.post(url, {"name": "telescope"}).status_code, 302)
        staff = get_user_model().objects.create_user("09121111111", is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.post(url, {"name": "telescope"}).status_code, 403)
        staff.is_superuser = True
        staff.save()
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url, {"name": "../bad"}).status_code, 400)
        self.assertEqual(self.client.post(url, {"name": "telescope"}).json()["name"], "telescope")
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(staff)
        self.assertEqual(csrf_client.post(url, {"name": "telescope"}).status_code, 403)

    def test_admin_add_page_contains_name_input_and_fetch_button(self):
        staff = get_user_model().objects.create_superuser("09122222222", "test-password")
        self.client.force_login(staff)
        response = self.client.get(reverse("admin:catalog_category_add"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-fetch-url="/admin/catalog/category/fetch-icon/"')
        self.assertContains(response, "دریافت آیکون")
        self.assertContains(response, "catalog/icon-input.js")
