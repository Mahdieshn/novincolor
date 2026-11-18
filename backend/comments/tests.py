from django.test import TestCase
from django.utils import timezone

from catalog.models import Product
from post.models import Post

from .models import Comment


class CommentMorphTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(name="پولیش", slug="polish", price=1000)
        self.post = Post.objects.create(
            title="مقاله", slug="post", content="<p>x</p>", status=Post.Status.PUBLISHED, published_at=timezone.now()
        )

    def test_one_table_serves_product_and_post(self):
        c1 = self.product.comments.create(body="عالی بود")
        c2 = self.post.comments.create(body="مفید بود")
        self.assertEqual(list(self.product.comments.all()), [c1])
        self.assertEqual(list(self.post.comments.all()), [c2])
        self.assertEqual(c1.content_object, self.product)
        self.assertEqual(c2.content_object, self.post)
        self.assertEqual(list(Comment.objects.for_object(self.post)), [c2])

    def test_new_comments_are_pending_until_approved(self):
        c = self.product.comments.create(body="سلام")
        self.assertFalse(Comment.objects.approved().exists())
        c.status = Comment.Status.APPROVED
        c.save()
        self.assertEqual(list(Comment.objects.approved()), [c])

    def test_deleting_the_object_deletes_its_comments(self):
        self.post.comments.create(body="x")
        self.post.delete()
        self.assertEqual(Comment.objects.count(), 0)


class CommentApiTests(TestCase):
    def setUp(self):
        from django.core.cache import cache
        from rest_framework.test import APIClient

        from accounts.models import User

        cache.clear()
        self.client = APIClient()
        self.user = User.objects.create_user(phone="09120000000", first_name="علی", last_name="رضایی")
        self.product = Product.objects.create(name="پولیش", slug="polish", price=1000)
        self.post = Post.objects.create(
            title="مقاله", slug="post", content="<p>x</p>", status=Post.Status.PUBLISHED, published_at=timezone.now()
        )

    def test_list_shows_only_approved_with_public_name(self):
        ok = self.product.comments.create(body="خوب", user=self.user, status=Comment.Status.APPROVED)
        self.product.comments.create(body="منتظر", user=self.user)
        self.post.comments.create(body="مال پست", status=Comment.Status.APPROVED)
        r = self.client.get("/api/products/polish/comments/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual([c["id"] for c in r.json()["results"]], [ok.id])
        self.assertEqual(r.json()["results"][0]["author"], "علی رضایی")
        self.assertNotIn("09120000000", r.content.decode())

    def test_replies_nested_and_only_approved(self):
        top = self.post.comments.create(body="سوال", status=Comment.Status.APPROVED)
        self.post.comments.create(body="جواب", parent=top, status=Comment.Status.APPROVED)
        self.post.comments.create(body="پنهان", parent=top)
        r = self.client.get("/api/posts/post/comments/")
        replies = r.json()["results"][0]["replies"]
        self.assertEqual([x["body"] for x in replies], ["جواب"])

    def test_post_requires_login(self):
        r = self.client.post("/api/products/polish/comments/", {"body": "x"}, format="json")
        self.assertIn(r.status_code, (401, 403))

    def test_post_creates_pending_and_ignores_status(self):
        self.client.force_authenticate(self.user)
        r = self.client.post("/api/posts/post/comments/", {"body": " سلام ", "status": 1}, format="json")
        self.assertEqual(r.status_code, 201)
        c = self.post.comments.get()
        self.assertEqual((c.body, c.status, c.user), ("سلام", Comment.Status.PENDING, self.user))

    def test_blank_body_rejected(self):
        self.client.force_authenticate(self.user)
        r = self.client.post("/api/products/polish/comments/", {"body": "   "}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_hidden_items_are_404(self):
        self.product.status = Product.Status.INACTIVE
        self.product.save()
        self.post.status = Post.Status.DRAFT
        self.post.save()
        self.assertEqual(self.client.get("/api/products/polish/comments/").status_code, 404)
        self.assertEqual(self.client.get("/api/posts/post/comments/").status_code, 404)

    def test_reply_must_target_approved_top_level_comment_of_same_item(self):
        self.client.force_authenticate(self.user)
        other = self.post.comments.create(body="جای دیگر", status=Comment.Status.APPROVED)
        pending = self.product.comments.create(body="منتظر")
        good = self.product.comments.create(body="خوب", status=Comment.Status.APPROVED)
        url = "/api/products/polish/comments/"
        self.assertEqual(self.client.post(url, {"body": "a", "parent": other.id}, format="json").status_code, 400)
        self.assertEqual(self.client.post(url, {"body": "a", "parent": pending.id}, format="json").status_code, 400)
        self.assertEqual(self.client.post(url, {"body": "a", "parent": good.id}, format="json").status_code, 201)

    def test_post_rate_limited(self):
        self.client.force_authenticate(self.user)
        codes = [
            self.client.post("/api/products/polish/comments/", {"body": "x"}, format="json").status_code
            for _ in range(11)
        ]
        self.assertEqual(codes[:10], [201] * 10)
        self.assertEqual(codes[10], 429)
