"""Writer area for approved contributors. Each writer sees and edits only their own posts."""

import secrets

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.text import slugify
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from . import workflow
from .models import Category, Post, PostBlock, Reference

TEXT_BLOCKS = {PostBlock.Type.HEADING, PostBlock.Type.PARAGRAPH, PostBlock.Type.LIST}


def parse_body(text):
    """Blank line separates blocks; "## " starts a heading; lines starting "- " form a list."""
    for chunk in text.replace("\r\n", "\n").split("\n\n"):
        chunk = chunk.strip()
        if not chunk:
            continue
        lines = chunk.split("\n")
        if chunk.startswith("## "):
            yield PostBlock.Type.HEADING, lines[0][3:].strip()
            lines = "\n".join(lines[1:]).strip().split("\n")
            chunk = "\n".join(lines)
            if not chunk:
                continue
        if all(line.startswith("- ") for line in lines):
            yield PostBlock.Type.LIST, "\n".join(line[2:] for line in lines)
        else:
            yield PostBlock.Type.PARAGRAPH, chunk


def render_body(blocks, lang):
    out = []
    for block in blocks:
        text = getattr(block, f"text_{lang}")
        if block.block_type == PostBlock.Type.HEADING:
            out.append(f"## {text}")
        elif block.block_type == PostBlock.Type.LIST:
            out.append("\n".join(f"- {line}" for line in text.splitlines()))
        else:
            out.append(text)
    return "\n\n".join(out)


class ArticleForm(forms.Form):
    language = forms.ChoiceField(label=gettext_lazy("Article language"), choices=[("ar", "العربية"), ("en", "English")])
    title = forms.CharField(label=gettext_lazy("Title"), max_length=250)
    summary = forms.CharField(label=gettext_lazy("Summary (shown in search results)"), max_length=160,
                              widget=forms.Textarea(attrs={"rows": 2}))
    categories = forms.ModelMultipleChoiceField(label=gettext_lazy("Categories"), queryset=Category.objects.all(), required=False)
    body = forms.CharField(label=gettext_lazy("Article text"), max_length=30000, widget=forms.Textarea(attrs={"rows": 18}),
                           help_text=gettext_lazy('Leave an empty line between paragraphs. Start a heading with "## " and list items with "- ".'))
    sources = forms.CharField(label=gettext_lazy("Sources"), max_length=5000, widget=forms.Textarea(attrs={"rows": 4}),
                              help_text=gettext_lazy("One source per line: Authors | Title | Year | link (year and link are optional)."))

    def clean_sources(self):
        refs = []
        for line in self.cleaned_data["sources"].splitlines():
            if not line.strip():
                continue
            authors, title, year, url = ([p.strip() for p in line.split("|")] + ["", "", ""])[:4]
            if not authors or not title:
                raise forms.ValidationError(_("Each source needs at least authors and a title, separated by |."))
            if year and not (year.isdecimal() and 1800 <= int(year) <= timezone.now().year + 1):
                raise forms.ValidationError(_("Check the year in your sources."))
            if url:
                url = forms.URLField().clean(url)
            refs.append({"authors": authors[:500], "title": title[:500], "year": int(year) if year else None, "url": url[:500]})
        if not refs:
            raise forms.ValidationError(_("Add at least one source."))
        return refs


def _editable(post):
    """Writers edit unpublished posts made of plain text blocks and simple sources, so nothing added by staff is lost."""
    return (post.status in (Post.Status.DRAFT, Post.Status.CHANGES)
            and all(b.block_type in TEXT_BLOCKS for b in post.blocks.all())
            and not any(r.doi or r.journal for r in post.references.all()))


def _initial(post):
    lang = "ar" if post.title_ar else "en"
    return {
        "language": lang,
        "title": getattr(post, f"title_{lang}"),
        "summary": getattr(post, f"summary_{lang}"),
        "categories": post.categories.all(),
        "body": render_body(post.blocks.all(), lang),
        "sources": "\n".join(f"{r.authors} | {r.title} | {r.year or ''} | {r.url}" for r in post.references.all()),
    }


@login_required
def home(request):
    posts = Post.objects.filter(author=request.user).order_by("-updated_at")
    return render(request, "writer/home.html", {"posts": posts})


@login_required
def edit(request, pk=None):
    post = get_object_or_404(Post, pk=pk, author=request.user) if pk else None
    if post and not _editable(post):
        return render(request, "403.html", status=403)
    # Only an administrator publishes. Everyone else sends posts into the review workflow.
    can_publish = request.user.is_superuser
    form = ArticleForm(request.POST or None, initial=_initial(post) if post else {"language": request.LANGUAGE_CODE})
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        lang = data["language"]
        action = request.POST.get("action")
        with transaction.atomic():
            post = post or Post(author=request.user, slug=_new_slug(data["title"]))
            post.title_en = post.title_ar = post.summary_en = post.summary_ar = ""
            setattr(post, f"title_{lang}", data["title"])
            setattr(post, f"summary_{lang}", data["summary"])
            post.save()
            post.categories.set(data["categories"])
            post.blocks.all().delete()  # rebuilt from the text box; only text blocks reach this point
            PostBlock.objects.bulk_create(
                PostBlock(post=post, order=i, block_type=kind, **{f"text_{lang}": text})
                for i, (kind, text) in enumerate(parse_body(data["body"])))
            post.references.all().delete()
            Reference.objects.bulk_create(Reference(post=post, order=i, **ref) for i, ref in enumerate(data["sources"]))
            if action == "publish" and can_publish:
                post = workflow.transition(post, Post.Status.PUBLISHED, request.user)
            elif action in ("review", "publish"):
                post = workflow.transition(post, Post.Status.REVIEW, request.user)
        messages.success(request, {
            Post.Status.PUBLISHED: _("Published."),
            Post.Status.REVIEW: _("Sent for review."),
            Post.Status.DRAFT: _("Draft saved."),
            Post.Status.CHANGES: _("Draft saved."),
        }[post.status])
        return redirect("writer:home")
    return render(request, "writer/form.html", {"form": form, "post": post, "can_publish": can_publish})


def _new_slug(title):
    base = slugify(title)[:180] or "article"
    return f"{base}-{secrets.token_hex(3)}"
