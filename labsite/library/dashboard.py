"""Staff-only content dashboard. Every view requires an active staff user."""

from functools import wraps
from urllib.parse import quote

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Case, Count, IntegerField, Value, When
from django.forms import inlineformset_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from . import workflow
from .models import LabTest, Post, PostBlock, PostEvent, Reference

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


def workflow_required(view):
    """Anyone with a dashboard role (staff, reviewer, proofreader, administrator), signed in with an authenticator code."""

    @wraps(view)
    def wrapped(request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return redirect(f"{reverse('accounts:login')}?next={quote(request.get_full_path())}")
        if not workflow.has_workflow_role(user):
            return redirect(f"{reverse('accounts:login')}?next={quote(request.get_full_path())}")
        if settings.REQUIRE_STAFF_2FA and not user.is_verified():
            return redirect(f"{reverse('accounts:otp')}?next={quote(request.get_full_path())}")
        return view(request, *args, **kwargs)

    return wrapped


class PostForm(forms.ModelForm):
    """Status is never a form field: it only changes through ``workflow.transition``."""

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if not (user and user.is_superuser):
            del self.fields["published_at"]  # only an administrator schedules a publish date

    class Meta:
        model = Post
        fields = [
            "kind", "audience", "published_at", "slug",
            "title_en", "title_ar", "summary_en", "summary_ar",
            "cover", "cover_alt", "video_url", "audio_file", "transcript_en", "transcript_ar",
            "categories", "tags",
        ]
        widgets = {"published_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")}


BlockFormSet = inlineformset_factory(
    Post, PostBlock, fields=["block_type", "order", "audience", "text_en", "text_ar", "image", "alt_text", "caption"], extra=2, can_delete=True)
RefFormSet = inlineformset_factory(
    Post, Reference, fields=["order", "authors", "title", "journal", "year", "doi", "url"], extra=1, can_delete=True)


STAGE_ORDER = [Post.Status.REVIEW, Post.Status.PROOF, Post.Status.CHANGES, Post.Status.APPROVED, Post.Status.DRAFT, Post.Status.PUBLISHED]


@workflow_required
def home(request):
    """The review queue: the stage this user works on comes first."""
    user = request.user
    mine_first = Case(When(author=user, then=Value(0)), default=Value(1), output_field=IntegerField())
    order = Case(*[When(status=st, then=Value(i)) for i, st in enumerate(STAGE_ORDER)], default=Value(99), output_field=IntegerField())
    posts = workflow.visible_posts(user).select_related("author").annotate(_o=order, _m=mine_first).order_by("_o", "_m", "-updated_at")[:100]
    counts = {st: n for st, n in workflow.visible_posts(user).values_list("status").annotate(n=Count("id")).order_by()}
    stages = [(st.value, st.label, counts.get(st.value, 0)) for st in STAGE_ORDER]
    return render(request, "dashboard/home.html", {"posts": posts, "stages": stages, "can_create": user.is_staff or user.is_superuser})


@workflow_required
def post_edit(request, pk=None):
    post = get_object_or_404(Post, pk=pk) if pk else None
    if post is None and not (request.user.is_staff or request.user.is_superuser):
        return render(request, "403.html", status=403)
    if post and not workflow.can_edit(request.user, post):
        return render(request, "403.html", status=403)
    form = PostForm(request.POST or None, request.FILES or None, instance=post, user=request.user)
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
    return render(request, "dashboard/post_form.html", {"form": form, "blocks": blocks, "refs": refs, "post": post,
                                                        "actions": workflow.available_transitions(request.user, post) if post else []})


@workflow_required
def post_review(request, pk):
    """Read a post in full, see its history, and make the moves this user is allowed to make."""
    post = get_object_or_404(workflow.visible_posts(request.user).select_related("author"), pk=pk)
    return render(request, "dashboard/post_review.html", {
        "post": post,
        "blocks": post.blocks.all(),
        "refs": post.references.all(),
        "events": post.events.select_related("user"),
        "actions": workflow.available_transitions(request.user, post),
        "can_edit": workflow.can_edit(request.user, post),
    })


@workflow_required
@require_POST
def post_transition(request, pk):
    post = get_object_or_404(workflow.visible_posts(request.user), pk=pk)
    to = request.POST.get("to", "")
    try:
        if to not in Post.Status.values:
            raise workflow.TransitionError(_("Unknown status."))
        post = workflow.transition(post, to, request.user, request.POST.get("note", ""))
    except workflow.TransitionError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, _("Moved to %(status)s.") % {"status": post.get_status_display()})
    # After a move the post may leave this user's stage: go back to the queue instead of a page they can no longer open.
    if workflow.visible_posts(request.user).filter(pk=post.pk).exists():
        return redirect("dashboard:post_review", pk=post.pk)
    return redirect("dashboard:home")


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
