"""Editorial workflow: who may move a post from one status to the next.

Every status change goes through ``transition``. Views never set ``Post.status`` themselves.
Roles are Django groups (see the ``setup_roles`` command); an Administrator is a superuser.
"""

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import Post, PostEvent

S = Post.Status

AUTHOR, REVIEWER, PROOFREADER, ADMIN = "author", "reviewer", "proofreader", "admin"

# (from status, to status) -> the role that may make the move.
TRANSITIONS = {
    (S.DRAFT, S.REVIEW): AUTHOR,
    (S.CHANGES, S.REVIEW): AUTHOR,
    (S.REVIEW, S.PROOF): REVIEWER,
    (S.REVIEW, S.CHANGES): REVIEWER,
    (S.PROOF, S.APPROVED): PROOFREADER,
    (S.PROOF, S.CHANGES): PROOFREADER,
    (S.APPROVED, S.PUBLISHED): ADMIN,
    (S.APPROVED, S.CHANGES): ADMIN,
    (S.PUBLISHED, S.DRAFT): ADMIN,  # unpublish
    (S.DRAFT, S.PUBLISHED): ADMIN,  # an administrator may publish their own draft directly; it is logged
    (S.CHANGES, S.PUBLISHED): ADMIN,
}

LABELS = {
    (S.DRAFT, S.REVIEW): _("Submit for review"),
    (S.CHANGES, S.REVIEW): _("Resubmit for review"),
    (S.REVIEW, S.PROOF): _("Pass to proofreading"),
    (S.REVIEW, S.CHANGES): _("Request changes"),
    (S.PROOF, S.APPROVED): _("Approve"),
    (S.PROOF, S.CHANGES): _("Request changes"),
    (S.APPROVED, S.PUBLISHED): _("Publish"),
    (S.APPROVED, S.CHANGES): _("Send back"),
    (S.PUBLISHED, S.DRAFT): _("Unpublish"),
    (S.DRAFT, S.PUBLISHED): _("Publish now"),
    (S.CHANGES, S.PUBLISHED): _("Publish now"),
}

NOTE_REQUIRED = {S.CHANGES}

ROLE_GROUPS = {
    "Reviewer": ["review_post"],
    "Proofreader": ["proofread_post"],
    "Course Manager": ["view_course", "add_course", "change_course", "delete_course"],
}


class TransitionError(Exception):
    """The move is not allowed for this user, or the post is not in the expected status."""


def _self_ok(user, post):
    """Nobody reviews or approves their own post. An administrator may, unless the setting turns it off."""
    if user.pk != post.author_id:
        return True
    return user.is_superuser and getattr(settings, "ALLOW_ADMIN_SELF_APPROVAL", True)


def role_allows(user, post, role):
    if not (user and user.is_authenticated and user.is_active):
        return False
    if role == AUTHOR:
        return user.is_superuser or post.author_id == user.pk
    if role == REVIEWER:
        return user.has_perm("library.review_post") and _self_ok(user, post)
    if role == PROOFREADER:
        return user.has_perm("library.proofread_post") and _self_ok(user, post)
    if role == ADMIN:
        return user.is_superuser and _self_ok(user, post)
    return False


def available_transitions(user, post):
    """The moves this user may make right now, as (to_status, label) pairs."""
    return [
        (to, LABELS[(frm, to)])
        for (frm, to), role in TRANSITIONS.items()
        if frm == post.status and role_allows(user, post, role)
    ]


@transaction.atomic
def transition(post, to_status, user, note=""):
    post = Post.objects.select_for_update().get(pk=post.pk)
    frm = post.status
    role = TRANSITIONS.get((frm, to_status))
    if role is None or not role_allows(user, post, role):
        raise TransitionError(_("You can't make this change."))
    note = (note or "").strip()
    if to_status in NOTE_REQUIRED and not note:
        raise TransitionError(_("Write a short note so the author knows what to change."))
    post.status = to_status
    if to_status == S.PUBLISHED:
        post.published_at = post.published_at or timezone.now()
    elif frm == S.PUBLISHED:
        post.published_at = None
    post.save(update_fields=["status", "published_at", "updated_at"])
    PostEvent.objects.create(post=post, user=user, from_status=frm, to_status=to_status, note=note[:2000])
    return post


def can_edit(user, post):
    """Authors edit their own drafts and returned posts; proofreaders edit in their stage; administrators edit anything."""
    if not (user and user.is_authenticated and user.is_active):
        return False
    if user.is_superuser:
        return True
    if post.author_id == user.pk and post.status in (S.DRAFT, S.CHANGES):
        return True
    return post.status == S.PROOF and user.has_perm("library.proofread_post") and post.author_id != user.pk


def visible_posts(user):
    """Posts a user may see in the dashboard queue: their own, plus the stage they work on."""
    if user.is_superuser:
        return Post.objects.all()
    q = Q(author=user)
    if user.has_perm("library.review_post"):
        q |= Q(status=S.REVIEW)
    if user.has_perm("library.proofread_post"):
        q |= Q(status=S.PROOF)
    return Post.objects.filter(q)


def has_workflow_role(user):
    return bool(user.is_authenticated and user.is_active and (
        user.is_superuser or user.is_staff or user.has_perm("library.review_post") or user.has_perm("library.proofread_post")))
