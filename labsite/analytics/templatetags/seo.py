import json

from django import template
from django.conf import settings
from django.utils.safestring import mark_safe

register = template.Library()


def _script(data):
    # A JSON-LD block is data, not executable script, so the strict CSP does not block it.
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return mark_safe(f'<script type="application/ld+json">{payload}</script>')


@register.simple_tag(takes_context=True)
def site_jsonld(context):
    base = context.get("SITE_BASE", "")
    return _script({
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": settings.SITE_NAME,
        "url": f"{base}/",
        "inLanguage": ["en", "ar"],
        "publisher": {
            "@type": "Person",
            "name": "Mostafa Mahmoud Shhata",
            "jobTitle": "Senior Clinical Coordinator",
            "sameAs": ["https://www.linkedin.com/in/mostafashhata24", "https://github.com/MOSTAFA4799"],
        },
    })


@register.simple_tag(takes_context=True)
def article_jsonld(context, post):
    return _script({
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": post.title[:110],
        "description": post.summary,
        "mainEntityOfPage": context["CANONICAL_URL"],
        "datePublished": post.published_at.isoformat(),
        "dateModified": post.updated_at.isoformat(),
        "author": {"@type": "Person", "name": post.author.first_name},
        "publisher": {"@type": "Organization", "name": settings.SITE_NAME},
    })
