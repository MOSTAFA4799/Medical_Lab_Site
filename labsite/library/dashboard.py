"""Staff-only content dashboard. Every view requires an active staff user."""

from functools import wraps
from urllib.parse import quote

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Case, IntegerField, Value, When
from django.forms import inlineformset_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .models import LabTest, Post, PostBlock, Reference

_staff = staff_member_required(login_url="accounts:login")


def staff_required(view):
    """Active staff, and (unless disabled) signed in with a one-time code from an authenticator app."""

    @_staff
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if settings.REQUIRE_STAFF_2FA and not request.user.is_verified():
            return redirect(f"{reverse('accounts:otp')}?next={quote(request.get_full_path())}")
        return view(request, *args, **kwargs)

    return wrapped


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = [
            "kind", "audience", "status", "published_at", "slug",
            "title_en", "title_ar", "summary_en", "summary_ar",
            "cover", "cover_alt", "video_url", "audio_file", "transcript_en", "transcript_ar",
            "categories", "tags",
        ]
        widgets = {"published_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")}


BlockFormSet = inlineformset_factory(
    Post, PostBlock, fields=["block_type", "order", "audience", "text_en", "text_ar", "image", "alt_text", "caption"], extra=2, can_delete=True)
RefFormSet = inlineformset_factory(
    Post, Reference, fields=["order", "authors", "title", "journal", "year", "doi", "url"], extra=1, can_delete=True)


@staff_required
def home(request):
    waiting_first = Case(When(status=Post.Status.REVIEW, then=Value(0)), default=Value(1), output_field=IntegerField())
    posts = Post.objects.select_related("author").order_by(waiting_first, "-updated_at")[:50]
    return render(request, "dashboard/home.html", {"posts": posts})


@staff_required
def post_edit(request, pk=None):
    post = get_object_or_404(Post, pk=pk) if pk else None
    if post and not (request.user.is_superuser or post.author_id == request.user.pk or request.user.has_perm("library.change_post")):
        return render(request, "403.html", status=403)
    form = PostForm(request.POST or None, request.FILES or None, instance=post)
    blocks = BlockFormSet(request.POST or None, request.FILES or None, instance=post, prefix="blocks")
    refs = RefFormSet(request.POST or None, instance=post, prefix="refs")
    if request.method == "POST" and form.is_valid() and blocks.is_valid() and refs.is_valid():
        obj = form.save(commit=False)
        if not obj.author_id:
            obj.author = request.user
        obj.save()
        form.save_m2m()
        for fs in (blocks, refs):
            fs.instance = obj
            fs.save()
        messages.success(request, _("Saved."))
        return redirect("dashboard:post_edit", pk=obj.pk)
    return render(request, "dashboard/post_form.html", {"form": form, "blocks": blocks, "refs": refs, "post": post})


@staff_required
@require_POST
def post_delete(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if not (request.user.is_superuser or request.user.has_perm("library.delete_post")):
        return render(request, "403.html", status=403)
    post.delete()
    messages.success(request, _("Deleted."))
    return redirect("dashboard:home")


class LabTestForm(forms.ModelForm):
    class Meta:
        model = LabTest
        fields = ["slug", "name_en", "name_ar", "specimen", "unit", "ref_low", "ref_high", "scale_min", "scale_max",
                  "range_note", "preparation_en", "preparation_ar", "meaning_en", "meaning_ar", "related_posts", "is_published"]


@staff_required
def test_list(request):
    return render(request, "dashboard/test_list.html", {"tests": LabTest.objects.all()})


@staff_required
def test_edit(request, pk=None):
    obj = get_object_or_404(LabTest, pk=pk) if pk else None
    form = LabTestForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        messages.success(request, _("Saved."))
        return redirect("dashboard:test_edit", pk=saved.pk)
    return render(request, "dashboard/test_form.html", {"form": form, "obj": obj})
