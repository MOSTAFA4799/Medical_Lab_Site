"""Staff-only content dashboard. Every view requires an active staff user."""

from django import forms
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.forms import inlineformset_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .models import Post, PostBlock, Reference

staff_required = staff_member_required(login_url="accounts:login")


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
    posts = Post.objects.select_related("author").order_by("-updated_at")[:50]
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
