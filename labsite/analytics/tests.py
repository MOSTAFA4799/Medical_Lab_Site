from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import NewAccount
from library.models import Sponsor

from .models import DailyPageStat, DailyVisitor

BROWSER = {"HTTP_USER_AGENT": "Mozilla/5.0 Test Browser"}


class VisitCountingTests(TestCase):
    def test_counts_views_and_unique_visitors(self):
        self.client.get("/en/", **BROWSER)
        self.client.get("/en/", **BROWSER)
        self.assertEqual(DailyPageStat.objects.get().views, 2)
        self.assertEqual(DailyVisitor.objects.count(), 1)

    def test_skips_bots_staff_and_private_pages(self):
        self.client.get("/en/", HTTP_USER_AGENT="Googlebot/2.1")
        self.client.get("/en/accounts/login/", **BROWSER)
        staff = NewAccount.objects.create_user("s@example.com", "s", "S", "x-Strong-pass-42", is_staff=True)
        self.client.force_login(staff)
        self.client.get("/en/", **BROWSER)
        self.assertFalse(DailyPageStat.objects.exists())

    def test_referrer_keeps_host_only(self):
        self.client.get("/en/", HTTP_REFERER="https://search.example/?q=private", **BROWSER)
        self.assertEqual(DailyPageStat.objects.get().source, "search.example")


@override_settings(REQUIRE_STAFF_2FA=False)
class KpiAndSponsorTests(TestCase):
    def test_kpis_are_staff_only(self):
        url = reverse("dashboard:kpis")
        self.assertEqual(self.client.get(url).status_code, 302)
        writer = NewAccount.objects.create_user("w@example.com", "w", "W", "x-Strong-pass-42")
        self.client.force_login(writer)
        self.assertEqual(self.client.get(url).status_code, 302)
        writer.is_staff = True
        writer.save()
        self.assertContains(self.client.get(url), "KPIs")

    def test_sponsor_click_is_counted_and_inactive_is_hidden(self):
        sponsor = Sponsor.objects.create(name="Acme", text_en="Hi", url="https://example.com/", is_active=True)
        url = reverse("library:sponsor_click", args=[sponsor.pk])
        self.client.get(url, HTTP_USER_AGENT="Googlebot/2.1")
        self.assertRedirects(self.client.get(url, **BROWSER), "https://example.com/", fetch_redirect_response=False)
        sponsor.refresh_from_db()
        self.assertEqual(sponsor.clicks, 1)
        sponsor.is_active = False
        sponsor.save()
        self.assertEqual(self.client.get(url).status_code, 404)


class SeoTests(TestCase):
    def test_sitemap_robots_and_head_tags(self):
        self.assertContains(self.client.get("/sitemap.xml"), "/ar/accounts/join/")
        self.assertContains(self.client.get("/robots.txt"), "Sitemap:")
        home = self.client.get("/en/")
        self.assertContains(home, 'rel="canonical" href="http://testserver/en/"')
        self.assertContains(home, 'hreflang="ar" href="http://testserver/ar/"')
        self.assertContains(home, "application/ld+json")
