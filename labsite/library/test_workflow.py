from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import NewAccount

from . import workflow
from .models import Post, PostEvent

S = Post.Status


def make_user(name, *, group=None, superuser=False):
    user = NewAccount.objects.create_user(f"{name}@example.com", name, name.title(), "x-Strong-pass-42")
    if superuser:
        user.is_superuser = user.is_staff = True
        user.save()
    if group:
        user.groups.add(Group.objects.get(name=group))
    return user


@override_settings(REQUIRE_STAFF_2FA=False)
class WorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_roles", verbosity=0)
        cls.author = make_user("author")
        cls.reviewer = make_user("reviewer", group="Reviewer")
        cls.proof = make_user("proof", group="Proofreader")
        cls.admin = make_user("admin", superuser=True)
        cls.other = make_user("other")

    def post(self, status=S.DRAFT, author=None):
        extra = {"published_at": "2020-01-01T00:00Z"} if status == S.PUBLISHED else {}
        return Post.objects.create(slug=f"p-{Post.objects.count()}", author=author or self.author, title_en="T", status=status, **extra)

    def test_full_path_to_published_is_logged(self):
        p = self.post()
        for to, user in [(S.REVIEW, self.author), (S.PROOF, self.reviewer), (S.APPROVED, self.proof), (S.PUBLISHED, self.admin)]:
            p = workflow.transition(p, to, user)
        self.assertEqual(p.status, S.PUBLISHED)
        self.assertIsNotNone(p.published_at)
        self.assertEqual(PostEvent.objects.filter(post=p).count(), 4)

    def test_wrong_role_cannot_move_a_post(self):
        p = self.post(S.REVIEW)
        for user in (self.author, self.proof, self.other):
            with self.assertRaises(workflow.TransitionError):
                workflow.transition(p, S.PROOF, user)
        self.assertEqual(Post.objects.get(pk=p.pk).status, S.REVIEW)

    def test_only_an_administrator_publishes(self):
        p = self.post(S.APPROVED)
        for user in (self.author, self.reviewer, self.proof):
            with self.assertRaises(workflow.TransitionError):
                workflow.transition(p, S.PUBLISHED, user)
        workflow.transition(p, S.PUBLISHED, self.admin)

    def test_skipping_a_stage_is_refused(self):
        p = self.post(S.DRAFT)
        with self.assertRaises(workflow.TransitionError):
            workflow.transition(p, S.PROOF, self.reviewer)

    def test_requesting_changes_needs_a_note(self):
        p = self.post(S.REVIEW)
        with self.assertRaises(workflow.TransitionError):
            workflow.transition(p, S.CHANGES, self.reviewer, "  ")
        p = workflow.transition(p, S.CHANGES, self.reviewer, "Add a source for the range.")
        self.assertEqual(p.latest_note, "Add a source for the range.")

    def test_nobody_reviews_their_own_post(self):
        self.reviewer.groups.add(Group.objects.get(name="Proofreader"))
        p = self.post(S.REVIEW, author=self.reviewer)
        with self.assertRaises(workflow.TransitionError):
            workflow.transition(p, S.PROOF, self.reviewer)

    def test_administrator_self_approval_follows_the_setting(self):
        p = self.post(S.APPROVED, author=self.admin)
        with override_settings(ALLOW_ADMIN_SELF_APPROVAL=False):
            with self.assertRaises(workflow.TransitionError):
                workflow.transition(p, S.PUBLISHED, self.admin)
        workflow.transition(p, S.PUBLISHED, self.admin)

    def test_unpublish_clears_the_date(self):
        p = self.post(S.APPROVED)
        p = workflow.transition(p, S.PUBLISHED, self.admin)
        p = workflow.transition(p, S.DRAFT, self.admin)
        self.assertIsNone(p.published_at)

    def test_editing_rules(self):
        self.assertTrue(workflow.can_edit(self.author, self.post(S.DRAFT)))
        self.assertFalse(workflow.can_edit(self.author, self.post(S.REVIEW)))
        self.assertFalse(workflow.can_edit(self.author, self.post(S.APPROVED)))
        self.assertTrue(workflow.can_edit(self.proof, self.post(S.PROOF)))
        self.assertFalse(workflow.can_edit(self.proof, self.post(S.REVIEW)))
        self.assertFalse(workflow.can_edit(self.reviewer, self.post(S.PROOF)))
        self.assertTrue(workflow.can_edit(self.admin, self.post(S.PUBLISHED)))

    def test_setup_roles_is_repeatable(self):
        call_command("setup_roles", verbosity=0)
        self.assertEqual(Group.objects.filter(name="Reviewer").count(), 1)
        self.assertTrue(self.reviewer.has_perm("library.review_post"))
        self.assertFalse(self.reviewer.has_perm("library.proofread_post"))


@override_settings(REQUIRE_STAFF_2FA=False)
class WorkflowViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_roles", verbosity=0)
        cls.author = make_user("author")
        cls.reviewer = make_user("reviewer", group="Reviewer")
        cls.other = make_user("other")
        cls.admin = make_user("admin", superuser=True)

    def make(self, status, author=None):
        return Post.objects.create(slug=f"v-{Post.objects.count()}", author=author or self.author, title_en="Hb", status=status)

    def move(self, post, to, note=""):
        return self.client.post(reverse("dashboard:post_transition", args=[post.pk]), {"to": to, "note": note})

    def test_queue_and_review_visibility(self):
        mine = self.make(S.DRAFT)
        waiting = self.make(S.REVIEW)
        self.client.force_login(self.reviewer)
        body = self.client.get(reverse("dashboard:home")).content.decode()
        self.assertIn(reverse("dashboard:post_review", args=[waiting.pk]), body)
        self.assertNotIn(reverse("dashboard:post_review", args=[mine.pk]), body)
        self.assertEqual(self.client.get(reverse("dashboard:post_review", args=[mine.pk])).status_code, 404)

    def test_user_without_a_role_is_sent_to_sign_in(self):
        p = self.make(S.REVIEW)
        self.client.force_login(self.other)
        for url in (reverse("dashboard:home"), reverse("dashboard:post_review", args=[p.pk])):
            self.assertEqual(self.client.get(url).status_code, 302)
        self.assertEqual(self.move(p, S.PROOF).status_code, 302)
        self.assertEqual(Post.objects.get(pk=p.pk).status, S.REVIEW)

    def test_reviewer_moves_a_post_and_cannot_publish(self):
        p = self.make(S.REVIEW)
        self.client.force_login(self.reviewer)
        self.move(p, S.PROOF)
        self.assertEqual(Post.objects.get(pk=p.pk).status, S.PROOF)
        # the post left the reviewer's stage, so the move sends them back to the queue, not to a 404
        p = self.make(S.REVIEW)
        response = self.move(p, S.CHANGES, "Needs a source.")
        self.assertRedirects(response, reverse("dashboard:home"), fetch_redirect_response=False)
        p = self.make(S.APPROVED)
        self.client.force_login(self.reviewer)
        self.assertEqual(self.move(p, S.PUBLISHED).status_code, 404)  # not visible to a reviewer
        self.assertEqual(Post.objects.get(pk=p.pk).status, S.APPROVED)

    def test_unknown_status_and_get_are_refused(self):
        p = self.make(S.REVIEW)
        self.client.force_login(self.reviewer)
        self.move(p, "nonsense")
        self.assertEqual(Post.objects.get(pk=p.pk).status, S.REVIEW)
        self.assertEqual(self.client.get(reverse("dashboard:post_transition", args=[p.pk])).status_code, 405)

    def test_status_is_not_a_form_field_and_only_admin_sets_a_date(self):
        from .dashboard import PostForm

        self.assertNotIn("status", PostForm(user=self.author).fields)
        self.assertNotIn("published_at", PostForm(user=self.author).fields)
        self.assertIn("published_at", PostForm(user=self.admin).fields)

    def test_author_sees_reviewer_note_in_writer_area(self):
        p = self.make(S.REVIEW)
        self.client.force_login(self.reviewer)
        self.move(p, S.CHANGES, "Cite the source.")
        self.client.force_login(self.author)
        self.assertContains(self.client.get(reverse("writer:home")), "Cite the source.")

    def test_every_dashboard_post_url_is_closed_to_anonymous_and_plain_users(self):
        p = self.make(S.REVIEW)
        urls = [reverse("dashboard:home"), reverse("dashboard:post_new"), reverse("dashboard:post_edit", args=[p.pk]),
                reverse("dashboard:post_review", args=[p.pk])]
        for user in (None, self.other):
            self.client.logout()
            if user:
                self.client.force_login(user)
            for url in urls:
                self.assertIn(self.client.get(url).status_code, (302, 403, 404), url)
            self.assertIn(self.move(p, S.PROOF).status_code, (302, 403, 404))
