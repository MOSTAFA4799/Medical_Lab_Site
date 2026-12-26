import cloudinary
from django.test import TestCase, override_settings

from emails.models import Email

from .models import AccessRequirement, Course, Enrollment, Lesson, LessonProgress, PublishStatus


@override_settings(CLOUDINARY_CLOUD_NAME="demo")
class CourseViewsTests(TestCase):
    """Run with:  python manage.py test courses"""

    def setUp(self):
        # Fake Cloudinary credentials: URLs are built locally, nothing is uploaded
        cloudinary.config(cloud_name="demo", api_key="test-key", api_secret="test-secret")

        self.course = Course.objects.create(
            title="Clinical Research Basics",
            description="Intro course",
            status=PublishStatus.PUBLISHED,
            access=AccessRequirement.EMAIL_REQUIRED,
        )
        self.lesson = Lesson.objects.create(
            course=self.course,
            title="Lesson 1",
            description="First lesson",
            status=PublishStatus.PUBLISHED,
            video="video/private/v1/sample.mp4",  # video but NO thumbnail
            order=1,
        )
        self.preview = Lesson.objects.create(
            course=self.course,
            title="Free preview",
            description="Open to all",
            status=PublishStatus.PUBLISHED,
            can_preview=True,
            order=0,
        )
        self.draft_course = Course.objects.create(
            title="Draft course", description="hidden", status=PublishStatus.DRAFT
        )

    def login_with_email(self, address="student@example.com"):
        email = Email.objects.create(email=address)
        session = self.client.session
        session["email_id"] = str(email.id)
        session.save()
        return email

    # --- pages load -------------------------------------------------------
    def test_home_page_shows_hero_and_published_courses_only(self):
        response = self.client.get("/en/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Latest courses")
        self.assertContains(response, "Clinical Research Basics")
        self.assertNotContains(response, "Draft course")

    def test_course_list_hides_drafts(self):
        response = self.client.get("/en/courses/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Clinical Research Basics")
        self.assertNotContains(response, "Draft course")

    def test_course_detail_works_when_lesson_has_video_but_no_thumbnail(self):
        # Previously crashed with NameError in Lesson.get_thumbnail()
        response = self.client.get(self.course.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Lesson 1")

    def test_draft_course_returns_404(self):
        response = self.client.get(self.draft_course.get_absolute_url())
        self.assertEqual(response.status_code, 404)

    def test_login_page_renders(self):
        response = self.client.get("/en/student/login/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sign in to watch courses")

    # --- access control ---------------------------------------------------
    def test_email_required_lesson_blocked_for_anonymous_visitor(self):
        response = self.client.get(self.lesson.get_absolute_url())
        self.assertEqual(response.status_code, 403)
        # No signed video URL may be sent to a visitor without access
        self.assertNotContains(response, "res.cloudinary.com/demo/video", status_code=403)

    def test_email_required_lesson_allowed_after_email_login(self):
        self.login_with_email()
        response = self.client.get(self.lesson.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-video-url="https://res.cloudinary.com/demo/video/private/s--')

    def test_free_preview_lesson_open_to_everyone(self):
        response = self.client.get(self.preview.get_absolute_url())
        self.assertEqual(response.status_code, 200)

    def test_inactive_email_has_no_access(self):
        email = self.login_with_email()
        email.active = False
        email.save()
        response = self.client.get(self.lesson.get_absolute_url())
        self.assertEqual(response.status_code, 403)

    def test_anyone_course_is_open(self):
        self.course.access = AccessRequirement.ANYONE
        self.course.save()
        response = self.client.get(self.lesson.get_absolute_url())
        self.assertEqual(response.status_code, 200)

    def test_coming_soon_lesson_shows_coming_soon_page(self):
        self.lesson.status = PublishStatus.COMING_SOON
        self.lesson.save()
        response = self.client.get(self.lesson.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Coming soon")

    def test_draft_lesson_returns_404(self):
        self.lesson.status = PublishStatus.DRAFT
        self.lesson.save()
        response = self.client.get(self.lesson.get_absolute_url())
        self.assertEqual(response.status_code, 404)


class ModelTests(TestCase):
    def test_public_id_generated_from_title(self):
        course = Course.objects.create(title="My Course", description="x")
        self.assertTrue(course.public_id.startswith("my-course-"))

    def test_public_id_prefix_uses_path(self):
        from .models import get_public_id_prefix

        course = Course.objects.create(title="My Course", description="x")
        self.assertEqual(get_public_id_prefix(course), f"courses/{course.public_id}")


@override_settings(CLOUDINARY_CLOUD_NAME="demo")
class IntegrationTests(TestCase):
    """Course pages inside the MS Lab shell: theme toggle, CSP and self-hosted assets."""

    def setUp(self):
        cloudinary.config(cloud_name="demo", api_key="test-key", api_secret="test-secret")
        self.course = Course.objects.create(
            title="BE Basics", description="x", status=PublishStatus.PUBLISHED, access=AccessRequirement.ANYONE
        )
        self.lesson = Lesson.objects.create(
            course=self.course, title="L1", description="d", status=PublishStatus.PUBLISHED,
            video="video/private/v1/sample.mp4",
        )

    def test_theme_toggle_and_script_on_course_pages(self):
        response = self.client.get("/en/courses/")
        self.assertContains(response, "data-theme-toggle")
        self.assertContains(response, "js/theme.js")

    def test_urls_follow_the_language_prefix(self):
        self.assertTrue(self.course.get_absolute_url().startswith("/en/courses/"))
        self.assertEqual(self.client.get(self.course.get_absolute_url().replace("/en/", "/ar/")).status_code, 200)

    def test_lesson_page_uses_self_hosted_player_without_inline_script(self):
        response = self.client.get(self.lesson.get_absolute_url())
        self.assertContains(response, "vendor/cloudinary-video-player/player.min.js")
        self.assertNotContains(response, "cdn.jsdelivr.net")
        import re
        tags = re.findall(r"<script\b[^>]*>", response.content.decode())
        inline = [t for t in tags if "src=" not in t and "ld+json" not in t]  # JSON-LD is data, not code
        self.assertEqual(inline, [])

    def test_csp_allows_cloudinary_media(self):
        csp = self.client.get(self.lesson.get_absolute_url())["Content-Security-Policy"]
        self.assertIn("https://res.cloudinary.com", csp)
        self.assertNotIn("'unsafe-inline'", csp)

    def test_storage_folder_is_independent_of_language(self):
        self.assertEqual(self.course.storage_path, f"courses/{self.course.public_id}")

    def test_course_pages_are_translated_to_arabic(self):
        response = self.client.get("/ar/courses/")
        self.assertContains(response, "الدورات")
        self.assertContains(response, 'dir="rtl"')
        self.assertContains(self.client.get(self.course.get_absolute_url().replace("/en/", "/ar/")), "درس واحد")


@override_settings(CLOUDINARY_CLOUD_NAME="demo")
class ProgressTests(TestCase):
    """Enrollment and lesson progress, keyed to the verified email in the session."""

    def setUp(self):
        cloudinary.config(cloud_name="demo", api_key="test-key", api_secret="test-secret")
        self.course = Course.objects.create(
            title="PK Basics", description="x", status=PublishStatus.PUBLISHED, access=AccessRequirement.EMAIL_REQUIRED
        )
        make = lambda t, o, **kw: Lesson.objects.create(  # noqa: E731
            course=self.course, title=t, description="d", status=PublishStatus.PUBLISHED, order=o, **kw
        )
        self.l1, self.l2 = make("One", 1), make("Two", 2)
        self.soon = Lesson.objects.create(course=self.course, title="Soon", description="d", status=PublishStatus.COMING_SOON, order=3)
        self.email = Email.objects.create(email="learner@example.com")
        self.other = Email.objects.create(email="other@example.com")

    def login(self, email=None):
        session = self.client.session
        session["email_id"] = str((email or self.email).id)
        session.save()

    def complete_url(self, lesson):
        return f"/en/courses/{self.course.public_id}/lessons/{lesson.public_id}/complete/"

    def test_complete_requires_post_and_verified_email(self):
        self.assertEqual(self.client.get(self.complete_url(self.l1)).status_code, 405)
        response = self.client.post(self.complete_url(self.l1))
        self.assertRedirects(response, "/en/student/login/", fetch_redirect_response=False)
        self.assertEqual(LessonProgress.objects.count(), 0)

    def test_completing_enrolls_saves_progress_and_goes_to_next_lesson(self):
        self.login()
        response = self.client.post(self.complete_url(self.l1))
        self.assertRedirects(response, self.l2.get_absolute_url(), fetch_redirect_response=False)
        self.assertTrue(LessonProgress.objects.filter(email=self.email, lesson=self.l1).exists())
        self.assertTrue(Enrollment.objects.filter(email=self.email, course=self.course).exists())

    def test_completing_twice_does_not_duplicate(self):
        self.login()
        self.client.post(self.complete_url(self.l1))
        self.client.post(self.complete_url(self.l1))
        self.assertEqual(LessonProgress.objects.count(), 1)

    def test_unmark(self):
        self.login()
        self.client.post(self.complete_url(self.l1))
        self.client.post(self.complete_url(self.l1), {"complete": "0"})
        self.assertEqual(LessonProgress.objects.count(), 0)

    def test_progress_is_per_email(self):
        self.login()
        self.client.post(self.complete_url(self.l1))
        self.login(self.other)
        response = self.client.get(self.course.get_absolute_url())
        self.assertEqual(response.context["progress"]["done"], 0)
        self.assertNotContains(response, "Continue learning")

    def test_coming_soon_is_not_trackable_and_not_counted(self):
        self.login()
        self.assertEqual(self.client.post(self.complete_url(self.soon)).status_code, 404)
        self.client.post(self.complete_url(self.l1))
        self.assertEqual(self.client.get(self.course.get_absolute_url()).context["progress"]["total"], 2)

    def test_cannot_complete_a_lesson_you_cannot_open(self):
        member_only = Course.objects.create(title="Members", description="x", status=PublishStatus.PUBLISHED, access=AccessRequirement.USER_REQUIRED)
        lesson = Lesson.objects.create(course=member_only, title="M1", description="d", status=PublishStatus.PUBLISHED)
        self.login()
        url = f"/en/courses/{member_only.public_id}/lessons/{lesson.public_id}/complete/"
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertEqual(LessonProgress.objects.count(), 0)

    def test_finishing_the_course(self):
        self.login()
        self.client.post(self.complete_url(self.l1))
        self.client.post(self.complete_url(self.l2))
        response = self.client.get(self.course.get_absolute_url())
        self.assertTrue(response.context["progress"]["finished"])
        self.assertContains(response, "Review the course")
        self.assertContains(response, "100%")

    def test_enroll_button_then_continue(self):
        self.login()
        response = self.client.post(f"/en/courses/{self.course.public_id}/enroll/")
        self.assertRedirects(response, self.l1.get_absolute_url(), fetch_redirect_response=False)
        self.assertContains(self.client.get(self.course.get_absolute_url()), "Continue learning")

    def test_progress_bar_has_no_inline_style(self):
        self.login()
        self.client.post(self.complete_url(self.l1))
        self.assertNotContains(self.client.get(self.course.get_absolute_url()), "style=")
