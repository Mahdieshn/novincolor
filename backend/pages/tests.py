from accounts.models import User
from django.test import TestCase, override_settings

from .models import ContactInfo, StaticPage, parse_body
from .serializers import tel_href


class PagesApiTests(TestCase):
    def test_every_page_is_seeded(self):
        for slug in StaticPage.Slug.values:
            r = self.client.get(f"/api/pages/{slug}/")
            self.assertEqual(r.status_code, 200, slug)
            self.assertTrue(r.json()["title"])

    def test_unknown_page_is_404(self):
        self.assertEqual(self.client.get("/api/pages/nope/").status_code, 404)

    def test_body_is_parsed_into_sections(self):
        page = StaticPage.objects.get(slug="about")
        page.body = "مقدمه\n\n## الف\nیک\nدو\n\nسه\n- x\n-  y \n\n## ب"
        page.save()
        sections = self.client.get("/api/pages/about/").json()["sections"]
        self.assertEqual(sections[0], {"heading": "", "paragraphs": ["مقدمه"], "items": []})
        self.assertEqual(sections[1], {"heading": "الف", "paragraphs": ["یک\nدو", "سه"], "items": ["x", "y"]})
        self.assertEqual(sections[2], {"heading": "ب", "paragraphs": [], "items": []})
        self.assertEqual(parse_body(""), [])

    def test_seeded_text_is_kept(self):
        faq = self.client.get("/api/pages/faq/").json()["sections"]
        self.assertEqual(len(faq), 11)
        self.assertTrue(all(s["heading"] and len(s["paragraphs"]) == 1 for s in faq))
        about = self.client.get("/api/pages/about/").json()["sections"]
        self.assertEqual(about[-1]["heading"], "تعهدات ما")
        self.assertEqual(len(about[-1]["items"]), 5)

    def test_edit_shows_up_immediately_and_seo_title_falls_back_to_title(self):
        page = StaticPage.objects.get(slug="terms")
        page.title, page.seo_title = "عنوان جدید", ""
        page.save()
        data = self.client.get("/api/pages/terms/").json()
        self.assertEqual(data["title"], "عنوان جدید")
        self.assertEqual(data["seo_title"], "عنوان جدید")

    def test_contact_info(self):
        data = self.client.get("/api/contact/").json()
        self.assertEqual(data["phone"]["href"], "tel:+982146832109")
        self.assertEqual(data["mobile"]["href"], "tel:+989321468021")
        self.assertEqual(data["email"], "info@novincolor.com")
        self.assertEqual(len(data["social"]), 3)
        self.assertEqual(set(data["social"][0]), {"label", "href", "handle"})

    def test_contact_info_without_a_row_does_not_crash(self):
        ContactInfo.objects.all().delete()
        r = self.client.get("/api/contact/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["phone"], {"display": "", "href": ""})

    def test_tel_href(self):
        self.assertEqual(tel_href("۰۲۱-۴۶۸۳۲۱۰۹"), "tel:+982146832109")
        self.assertEqual(tel_href(""), "")


@override_settings(ADMIN_GATE_ENABLED=True)
class PagesAdminTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_superuser("09120000001", "pw12345!x")
        self.client.force_login(self.staff)
        self.client.post("/admin/", {"password": "pw12345!x"})  # second step of the admin gate

    def test_pages_cannot_be_added_or_deleted(self):
        page = StaticPage.objects.get(slug="faq")
        self.assertEqual(self.client.get(f"/admin/pages/staticpage/{page.pk}/change/").status_code, 200)
        self.assertEqual(self.client.get("/admin/pages/staticpage/add/").status_code, 403)
        self.assertEqual(self.client.get(f"/admin/pages/staticpage/{page.pk}/delete/").status_code, 403)

    def test_contact_info_is_a_single_row(self):
        self.assertEqual(self.client.get("/admin/pages/contactinfo/add/").status_code, 403)
        info = ContactInfo.objects.get()
        self.assertEqual(self.client.get(f"/admin/pages/contactinfo/{info.pk}/change/").status_code, 200)

    def test_page_text_is_one_field(self):
        page = StaticPage.objects.get(slug="faq")
        html = self.client.get(f"/admin/pages/staticpage/{page.pk}/change/").content.decode()
        self.assertIn('name="body"', html)
        self.assertNotIn("TOTAL_FORMS", html)
