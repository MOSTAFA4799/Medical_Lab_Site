from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import LabTest, Post


class PostSitemap(Sitemap):
    i18n = True
    alternates = True
    x_default = True
    changefreq = "weekly"

    def items(self):
        return Post.objects.published()

    def lastmod(self, obj):
        return obj.updated_at


class TestSitemap(Sitemap):
    i18n = True
    alternates = True
    x_default = True
    changefreq = "monthly"

    def items(self):
        return LabTest.objects.filter(is_published=True)

    def lastmod(self, obj):
        return obj.updated_at


class PageSitemap(Sitemap):
    i18n = True
    alternates = True
    x_default = True
    changefreq = "weekly"

    def items(self):
        return ["home", "library:list", "library:test_list", "accounts:join"]

    def location(self, name):
        return reverse(name)


SITEMAPS = {"pages": PageSitemap, "posts": PostSitemap, "tests": TestSitemap}
