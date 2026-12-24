from datetime import timedelta

from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import NewAccount
from .models import Post
from .validators import video_embed_url


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = NewAccount.objects.create_user("s@x.org", "staff", "Sam", password="a-long-test-password-1", is_staff=True)
        cls.reader = NewAccount.objects.create_user("r@x.org", "reader", "Rae", password="a-long-test-password-1")

    def make(self, slug, **kw):
        kw.setdefault("title_en", slug)
        return Post.objects.create(slug=slug, author=self.staff, **kw)


class VisibilityTests(Base):
    def test_only_published_past_posts_are_public(self):
        now = timezone.now()
        self.make("live", status="pub", published_at=now - timedelta(hours=1))
        self.make("draft")
        self.make("scheduled", status="pub", published_at=now + timedelta(days=1))
        self.assertEqual(list(Post.objects.published().values_list("slug", flat=True)), ["live"])
        self.assertEqual(self.client.get("/en/library/live/").status_code, 200)
        self.assertEqual(self.client.get("/en/library/draft/").status_code, 404)
        self.assertEqual(self.client.get("/en/library/scheduled/").status_code, 404)

    def test_db_rejects_published_without_date(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make("bad", status="pub")

    def test_arabic_falls_back_to_english(self):
        self.make("t", title_en="Hemoglobin", status="pub", published_at=timezone.now())
        self.assertContains(self.client.get("/ar/library/t/"), "Hemoglobin")


class DashboardTests(Base):
    def test_anonymous_and_non_staff_are_redirected(self):
        self.assertEqual(self.client.get("/en/dashboard/").status_code, 302)
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get("/en/dashboard/").status_code, 302)

    def test_staff_can_open_dashboard(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get("/en/dashboard/").status_code, 200)
        self.assertEqual(self.client.get("/en/dashboard/posts/new/").status_code, 200)

    def test_delete_requires_post(self):
        p = self.make("d")
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("dashboard:post_delete", args=[p.pk])).status_code, 405)

    def test_no_public_registration(self):
        self.assertEqual(self.client.get("/en/accounts/register/").status_code, 404)


class VideoUrlTests(TestCase):
    def test_accepts_known_hosts_only(self):
        self.assertEqual(video_embed_url("https://youtu.be/dQw4w9WgXcQ"), "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ")
        self.assertTrue(video_embed_url("https://vimeo.com/123456").startswith("https://player.vimeo.com/video/123456"))
        for bad in ("http://youtu.be/dQw4w9WgXcQ", "https://evil.com/watch?v=dQw4w9WgXcQ", "https://youtu.be/x\"onload=1", "javascript:alert(1)"):
            self.assertIsNone(video_embed_url(bad))


class HealthTests(TestCase):
    def test_healthz(self):
        self.assertEqual(self.client.get("/healthz").json(), {"status": "ok"})


class BlockAudienceTests(Base):
    def test_blocks_carry_audience_marker(self):
        from .models import PostBlock
        p = self.make("a", status="pub", published_at=timezone.now(), audience="both")
        PostBlock.objects.create(post=p, block_type="paragraph", text_en="Plain", audience="general")
        PostBlock.objects.create(post=p, block_type="paragraph", text_en="Method", audience="scientific")
        html = self.client.get("/en/library/a/").content.decode()
        self.assertIn('data-for="general"', html)
        self.assertIn('data-for="scientific"', html)

    def test_text_is_escaped(self):
        from .models import PostBlock
        p = self.make("x", status="pub", published_at=timezone.now())
        PostBlock.objects.create(post=p, block_type="paragraph", text_en="<script>alert(1)</script>")
        self.assertNotIn("<script>alert(1)", self.client.get("/en/library/x/").content.decode())


class ArabicUiTests(TestCase):
    def test_arabic_page_is_rtl_and_translated(self):
        html = self.client.get("/ar/").content.decode()
        self.assertIn('dir="rtl"', html)
        self.assertIn("تصفح المكتبة", html)
