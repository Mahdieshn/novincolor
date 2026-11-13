from datetime import timedelta

from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.utils import timezone

from accounts.models import User

from .models import Post, PostCategory, Tag
from .sanitize import clean_html


def make_post(**kwargs):
    data = {"title": "راهنمای پولیش", "slug": "راهنمای-پولیش", "content": "<p>متن</p>", "status": Post.Status.PUBLISHED}
    data.update(kwargs)
    return Post.objects.create(**data)


class PostModelTests(TestCase):
    def test_new_post_is_a_draft(self):
        post = Post.objects.create(title="x", slug="x", content="<p>y</p>")
        self.assertEqual(post.status, Post.Status.DRAFT)
        self.assertIsNone(post.published_at)

    def test_publishing_sets_published_at(self):
        self.assertIsNotNone(make_post().published_at)

    def test_explicit_published_at_is_kept(self):
        when = timezone.now() - timedelta(days=3)
        self.assertEqual(make_post(published_at=when).published_at, when)

    def test_slug_is_unique(self):
        make_post()
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_post()

    def test_deleting_category_or_author_keeps_the_post(self):
        user = User.objects.create_user("09120000000", is_staff=True)
        post = make_post(category=PostCategory.objects.create(name="آموزش", slug="learn"), author=user)
        post.category.delete()
        user.delete()
        post.refresh_from_db()
        self.assertIsNone(post.category)
        self.assertIsNone(post.author)


class SanitizeTests(TestCase):
    def test_editor_output_is_kept(self):
        html = (
            '<h2>عنوان</h2><p>متن <strong>پررنگ</strong> و <a href="https://a.test/x">لینک</a></p>'
            '<figure class="image"><img src="/media/uploads/a.png" alt="پولیش"><figcaption>زیرنویس</figcaption></figure>'
        )
        out = clean_html(html)
        for part in ("<h2>عنوان</h2>", "<strong>پررنگ</strong>", 'src="/media/uploads/a.png"', 'alt="پولیش"', "<figcaption>"):
            self.assertIn(part, out)

    def test_scripts_handlers_and_bad_links_are_removed(self):
        out = clean_html(
            '<p onclick="x()">a</p><script>alert(1)</script><a href="javascript:alert(1)">b</a>'
            '<img src="x" onerror="alert(1)"><iframe src="https://evil.test"></iframe><style>p{}</style>'
        )
        for bad in ("<script", "alert(1)", "onclick", "onerror", "javascript:", "<iframe", "<style"):
            self.assertNotIn(bad, out)

    def test_external_links_get_rel(self):
        self.assertIn('rel="noopener noreferrer"', clean_html('<a href="https://a.test" target="_blank">x</a>'))

    def test_content_is_cleaned_when_saved(self):
        post = make_post(content="<p>ok</p><script>alert(1)</script>")
        post.refresh_from_db()
        self.assertEqual(post.content, "<p>ok</p>")


class PostAPITests(TestCase):
    def test_list_shows_only_published_posts_newest_first(self):
        old = make_post(slug="old", title="قدیمی", published_at=timezone.now() - timedelta(days=5))
        new = make_post(slug="new", title="جدید", published_at=timezone.now() - timedelta(days=1))
        make_post(slug="draft", status=Post.Status.DRAFT)
        make_post(slug="later", published_at=timezone.now() + timedelta(days=2))
        body = self.client.get("/api/posts/").json()
        self.assertEqual([p["slug"] for p in body["results"]], [new.slug, old.slug])

    def test_list_has_no_content(self):
        make_post(excerpt="خلاصه")
        item = self.client.get("/api/posts/").json()["results"][0]
        self.assertEqual(item["excerpt"], "خلاصه")
        self.assertNotIn("content", item)
        self.assertIsNone(item["cover"])
        self.assertIsNone(item["category"])
        self.assertEqual(item["tags"], [])

    def test_search(self):
        make_post(slug="a", title="پولیش بدنه")
        make_post(slug="b", title="شامپو", excerpt="مخصوص پولیش")
        make_post(slug="c", title="واکس")
        found = self.client.get("/api/posts/", {"q": "پولیش"}).json()["results"]
        self.assertEqual({p["slug"] for p in found}, {"a", "b"})

    def test_filter_by_category_and_tag(self):
        learn = PostCategory.objects.create(name="آموزش", slug="learn")
        news = PostCategory.objects.create(name="اخبار", slug="news")
        wax, spray = Tag.objects.create(name="واکس", slug="wax"), Tag.objects.create(name="اسپری", slug="spray")
        a = make_post(slug="a", category=learn)
        a.tags.add(wax, spray)
        b = make_post(slug="b", category=news)
        b.tags.add(wax)
        slugs = lambda **q: {p["slug"] for p in self.client.get("/api/posts/", q).json()["results"]}  # noqa: E731
        self.assertEqual(slugs(category="learn"), {"a"})
        self.assertEqual(slugs(tag="wax"), {"a", "b"})
        self.assertEqual(slugs(tag="spray", category="learn"), {"a"})
        self.assertEqual(slugs(tag="spray", category="news"), set())

    def test_detail_by_persian_slug(self):
        make_post(excerpt="خلاصه", content="<p>متن کامل</p>")
        body = self.client.get("/api/posts/راهنمای-پولیش/").json()
        self.assertEqual(body["content"], "<p>متن کامل</p>")
        self.assertEqual(body["seo_title"], "راهنمای پولیش")  # falls back to the title
        self.assertEqual(body["seo_description"], "خلاصه")  # falls back to the excerpt

    def test_author_is_the_public_name_never_the_phone(self):
        user = User.objects.create_user("09125550000", first_name="علی", last_name="رضایی", is_staff=True)
        make_post(slug="with", author=user)
        make_post(slug="without")
        make_post(slug="nameless", author=User.objects.create_user("09126660000", is_staff=True))
        self.assertEqual(self.client.get("/api/posts/with/").json()["author"], "علی رضایی")
        self.assertEqual(self.client.get("/api/posts/without/").json()["author"], "نوین کالر")
        self.assertEqual(self.client.get("/api/posts/nameless/").json()["author"], "نوین کالر")
        self.assertNotIn("0912555", self.client.get("/api/posts/with/").content.decode())

    def test_draft_and_scheduled_posts_are_404(self):
        make_post(slug="draft", status=Post.Status.DRAFT)
        make_post(slug="later", published_at=timezone.now() + timedelta(days=2))
        self.assertEqual(self.client.get("/api/posts/draft/").status_code, 404)
        self.assertEqual(self.client.get("/api/posts/later/").status_code, 404)
        self.assertEqual(self.client.get("/api/posts/nope/").status_code, 404)

    def test_category_and_tag_lists_count_only_visible_posts(self):
        learn = PostCategory.objects.create(name="آموزش", slug="learn")
        wax = Tag.objects.create(name="واکس", slug="wax")
        make_post(slug="a", category=learn).tags.add(wax)
        make_post(slug="draft", category=learn, status=Post.Status.DRAFT).tags.add(wax)
        make_post(slug="later", category=learn, published_at=timezone.now() + timedelta(days=1)).tags.add(wax)
        cats = self.client.get("/api/post-categories/").json()
        tags = self.client.get("/api/post-tags/").json()
        self.assertEqual((cats[0]["slug"], cats[0]["post_count"]), ("learn", 1))
        self.assertEqual((tags[0]["slug"], tags[0]["post_count"]), ("wax", 1))


class BlogEditorUploadTests(TestCase):
    def test_only_staff_can_upload_images(self):
        self.assertEqual(self.client.post("/ckeditor5/image_upload/").status_code, 403)
        self.client.force_login(User.objects.create_user("09127770000", is_staff=False))
        self.assertEqual(self.client.post("/ckeditor5/image_upload/").status_code, 403)

    @override_settings(ADMIN_GATE_ENABLED=False)  # the second-password gate in front of /admin/ is tested in accounts
    def test_admin_post_form_loads_the_editor(self):
        admin = User.objects.create_superuser("09128880000")
        self.client.force_login(admin)
        r = self.client.get("/admin/post/post/add/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("ckeditor", r.content.decode().lower())
