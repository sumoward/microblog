from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Post


class PostModelTest(TestCase):
    def setUp(self):
        self.author = User.objects.create_user("author", password="pw")

    def test_slug_generated_from_title(self):
        post = Post.objects.create(title="Hello World", content="x", author=self.author)
        self.assertEqual(post.slug, "hello-world")
        self.assertEqual(str(post), "Hello World")
        self.assertEqual(post.get_absolute_url(), "/blog/hello-world/")

    def test_live_only_returns_published(self):
        Post.objects.create(title="Live", content="x", author=self.author)
        Post.objects.create(title="Draft", content="x", author=self.author, published=False)
        self.assertEqual([p.title for p in Post.objects.live()], ["Live"])


class SmokeTest(TestCase):
    def setUp(self):
        author = User.objects.create_user("author", password="pw")
        Post.objects.create(title="Live", content="Body text", author=author)
        Post.objects.create(title="Draft", content="x", author=author, published=False)

    def test_homepage(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, reverse("blog:list"))
        self.assertContains(response, "/static/css/bootstrap.min.css")

    def test_post_list_shows_only_published(self):
        response = self.client.get(reverse("blog:list"))
        self.assertContains(response, "Live")
        self.assertNotContains(response, "Draft")

    def test_post_detail(self):
        self.assertContains(self.client.get("/blog/live/"), "Body text")
        self.assertEqual(self.client.get("/blog/draft/").status_code, 404)

    def test_admin_login_page(self):
        self.assertEqual(self.client.get("/admin/login/").status_code, 200)
