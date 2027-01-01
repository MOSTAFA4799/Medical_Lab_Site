from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from library.models import Post

from .models import ContributorApplication, NewAccount

DATA = {
    "first_name": "Test Writer", "email": "writer@example.com", "user_name": "writer1",
    "password1": "x-Strong-pass-42", "password2": "x-Strong-pass-42",
    "specialty": "Lab specialist", "motivation": "Hematology", "accept_terms": "on",
}
ARTICLE = {
    "language": "en", "title": "Ferritin", "summary": "About ferritin",
    "body": "## Intro\n\nText here.\n\n- one\n- two", "sources": "Smith J | A book | 2020 |",
}


class JoinTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_application_creates_inactive_account_without_rights(self):
        response = self.client.post(reverse("accounts:join"), {**DATA, "is_staff": "on", "is_active": "on"})
        self.assertRedirects(response, reverse("accounts:join_done"))
        user = NewAccount.objects.get()
        self.assertFalse(user.is_active or user.is_staff or user.is_superuser)
        self.client.post(reverse("accounts:login"), {"username": "writer1", "password": DATA["password1"]})
        self.assertNotIn("_auth_user_id", self.client.session)
        ContributorApplication.objects.get().approve()
        self.assertTrue(NewAccount.objects.get().is_active)

    def test_rules_must_be_accepted_and_honeypot_empty(self):
        self.client.post(reverse("accounts:join"), {**DATA, "accept_terms": ""})
        self.client.post(reverse("accounts:join"), {**DATA, "website": "spam"})
        self.assertFalse(NewAccount.objects.exists())

    def test_throttle(self):
        for _ in range(5):
            self.client.post(reverse("accounts:join"), {})
        self.assertEqual(self.client.post(reverse("accounts:join"), {}).status_code, 429)


class WriterTests(TestCase):
    def setUp(self):
        self.user = NewAccount.objects.create_user("w@example.com", "w", "W", "x-Strong-pass-42")
        self.client.force_login(self.user)

    def test_without_permission_publish_goes_to_review(self):
        self.client.post(reverse("writer:new"), {**ARTICLE, "action": "publish"})
        post = Post.objects.get()
        self.assertEqual(post.status, Post.Status.REVIEW)
        self.assertEqual([b.block_type for b in post.blocks.all()], ["heading", "paragraph", "list"])
        self.assertEqual(post.references.get().year, 2020)

    def test_legacy_publish_permission_no_longer_publishes(self):
        from django.contrib.auth.models import Permission

        self.user.user_permissions.add(Permission.objects.get(codename="publish_post"))
        self.client.post(reverse("writer:new"), {**ARTICLE, "action": "publish"})
        self.assertEqual(Post.objects.get().status, Post.Status.REVIEW)

    def test_administrator_publishes(self):
        self.user.is_superuser = self.user.is_staff = True
        self.user.save()
        self.client.post(reverse("writer:new"), {**ARTICLE, "action": "publish"})
        post = Post.objects.get()
        self.assertEqual(post.status, Post.Status.PUBLISHED)
        self.assertIsNotNone(post.published_at)

    def test_sources_are_required_and_others_posts_are_hidden(self):
        self.client.post(reverse("writer:new"), {**ARTICLE, "sources": "no separator"})
        self.assertFalse(Post.objects.exists())
        other = NewAccount.objects.create_user("o@example.com", "o", "O", "x-Strong-pass-42")
        post = Post.objects.create(slug="p", author=other, title_en="T")
        self.assertEqual(self.client.get(reverse("writer:edit", args=[post.pk])).status_code, 404)

    def test_published_post_cannot_be_edited(self):
        post = Post.objects.create(slug="p", author=self.user, title_en="T", status="pub", published_at="2020-01-01T00:00Z")
        self.assertEqual(self.client.get(reverse("writer:edit", args=[post.pk])).status_code, 403)
