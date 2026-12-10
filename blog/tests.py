"""
This file demonstrates writing tests using the unittest module. These will pass
when you run "manage.py test".

Replace this with more appropriate tests for your application.
"""

from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse

from .models import Post


class SimpleTest(TestCase):
    def test_basic_addition(self):
        """
        Tests that 1 + 1 always equals 2.
        """
        self.assertEqual(1 + 1, 2)


class PostTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = get_user_model().objects.create_user(username="author")
        cls.live_post = Post.objects.create(
            title="Published entry", content="<b>Not markup</b>", author=cls.author
        )
        cls.draft = Post.objects.create(
            title="A secret draft", content="Not public", author=cls.author, published=False
        )

    def test_public_pages_only_show_published_posts(self):
        home = self.client.get(reverse("home"))
        self.assertContains(home, reverse("blog:list"))
        listing = self.client.get(reverse("blog:list"))
        self.assertContains(listing, self.live_post.get_absolute_url())
        self.assertNotContains(listing, self.draft.title)
        self.assertEqual(self.client.get(self.draft.get_absolute_url()).status_code, 404)

    def test_post_content_is_escaped(self):
        detail = self.client.get(self.live_post.get_absolute_url())
        self.assertContains(detail, "&lt;b&gt;Not markup&lt;/b&gt;")
        self.assertNotContains(detail, "<b>Not markup</b>")

    def test_published_posts_are_paginated(self):
        for i in range(20):
            Post.objects.create(title=f"Post {i}", content="Example", author=self.author)
        first = self.client.get(reverse("blog:list"))
        second = self.client.get(reverse("blog:list"), {"page": 2})
        self.assertEqual(len(first.context["post_list"]), 20)
        self.assertEqual(list(second.context["post_list"]), [self.live_post])

    def test_generated_slugs_are_distinct_and_reversible(self):
        for title in ("Same title", "東京", "🎉", "a" * 255):
            with self.subTest(title=title):
                first = Post.objects.create(title=title, author=self.author)
                second = Post.objects.create(title=title, author=self.author)
                self.assertNotEqual(first.slug, second.slug)
                self.assertLessEqual(len(second.slug), 255)
                self.assertEqual(self.client.get(first.get_absolute_url()).context["post"], first)
                self.assertEqual(self.client.get(second.get_absolute_url()).context["post"], second)
        self.live_post.title = "Retitled"
        original_url = self.live_post.get_absolute_url()
        self.live_post.save()
        self.assertEqual(self.live_post.get_absolute_url(), original_url)

    def test_admin_requires_login_and_can_create_a_draft(self):
        add_url = reverse("admin:blog_post_add")
        response = self.client.get(add_url)
        self.assertRedirects(response, f"{reverse('admin:login')}?next={add_url}")
        admin = get_user_model().objects.create_superuser(username="editor")
        self.client.force_login(admin)
        response = self.client.post(
            add_url,
            {"title": "From the admin", "content": "Draft", "author": admin.pk, "_save": "Save"},
        )
        self.assertRedirects(response, reverse("admin:blog_post_changelist"))
        post = Post.objects.get(title="From the admin")
        self.assertEqual(post.slug, "from-the-admin")
        self.assertFalse(post.published)
        self.assertEqual(self.client.get(post.get_absolute_url()).status_code, 404)

    @override_settings(SECURE_SSL_REDIRECT=True, SESSION_COOKIE_SECURE=True)
    def test_https_redirect_and_secure_session_cookie(self):
        self.assertRedirects(
            self.client.get(reverse("home")),
            "https://testserver/",
            status_code=301,
            fetch_redirect_response=False,
        )
        self.client.force_login(self.author)
        self.assertTrue(self.client.cookies["sessionid"]["secure"])


class LegacySlugMigrationTests(TransactionTestCase):
    def test_repairs_legacy_slugs_without_stealing_existing_urls(self):
        before = [("blog", "0001_initial")]
        after = [("blog", "0002_unique_post_slugs")]
        executor = MigrationExecutor(connection)
        executor.migrate(before)
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(after))
        old_apps = executor.loader.project_state(before).apps
        author = old_apps.get_model("auth", "User").objects.create(username="legacy")
        posts = old_apps.get_model("blog", "Post").objects
        blank = posts.create(slug="", title="Existing URL", author=author)
        existing = posts.create(slug="existing-url", title="Title 1", author=author)
        duplicate = posts.create(slug="existing-url", title="Title 2", author=author)
        invalid = posts.create(slug="bad/slug", title="Title 3", author=author, published=False)
        older_draft = posts.create(
            slug="public-link", title="Unpublished draft", author=author, published=False
        )
        public = posts.create(slug="public-link", title="Public entry", author=author)

        MigrationExecutor(connection).migrate(after)

        slugs = dict(Post.objects.values_list("pk", "slug"))
        self.assertEqual(slugs[existing.pk], "existing-url")
        self.assertEqual(slugs[duplicate.pk], "title-2")
        self.assertEqual(slugs[invalid.pk], "title-3")
        self.assertNotEqual(slugs[blank.pk], "existing-url")
        self.assertFalse(Post.objects.get(pk=invalid.pk).published)
        self.assertEqual(slugs[older_draft.pk], "unpublished-draft")
        self.assertEqual(slugs[public.pk], "public-link")
        self.assertContains(self.client.get("/blog/public-link/"), public.title)


class PostModelTest(TestCase):
    def setUp(self):
        self.author = get_user_model().objects.create_user("author", password="pw")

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
        author = get_user_model().objects.create_user("author", password="pw")
        Post.objects.create(title="Live", content="Body text", author=author)
        Post.objects.create(title="Draft", content="x", author=author, published=False)

    def test_homepage(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, reverse("blog:list"))
        self.assertContains(response, "/static/blog/site.css")

    def test_post_list_shows_only_published(self):
        response = self.client.get(reverse("blog:list"))
        self.assertContains(response, "Live")
        self.assertNotContains(response, "Draft")

    def test_post_detail(self):
        self.assertContains(self.client.get("/blog/live/"), "Body text")
        self.assertEqual(self.client.get("/blog/draft/").status_code, 404)

    def test_admin_login_page(self):
        self.assertEqual(self.client.get("/admin/login/").status_code, 200)


@override_settings(
    ALLOWED_HOSTS=["example.herokuapp.com"],
    SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"),
    SECURE_SSL_REDIRECT=True,
    CSRF_COOKIE_SECURE=True,
)
class ProxyHttpsCsrfTest(TestCase):
    def test_admin_login_post_behind_https_proxy(self):
        get_user_model().objects.create_superuser("admin", "a@example.com", "pw")
        client = self.client_class(enforce_csrf_checks=True)
        login_url = reverse("admin:login")
        client.get(
            login_url,
            HTTP_HOST="example.herokuapp.com",
            HTTP_X_FORWARDED_PROTO="https",
        )
        admin_url = reverse("admin:index")
        token = client.cookies["csrftoken"].value
        response = client.post(
            login_url,
            {"username": "admin", "password": "pw", "csrfmiddlewaretoken": token, "next": admin_url},
            HTTP_HOST="example.herokuapp.com",
            HTTP_ORIGIN="https://example.herokuapp.com",
            HTTP_X_FORWARDED_PROTO="https",
        )
        self.assertRedirects(response, admin_url, fetch_redirect_response=False)
