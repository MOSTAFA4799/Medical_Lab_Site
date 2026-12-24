from django.contrib.sitemaps import Sitemap

from .models import Post


class PostSitemap(Sitemap):
    i18n = True
    changefreq = "weekly"

    def items(self):
        return Post.objects.published()

    def lastmod(self, obj):
        return obj.updated_at
