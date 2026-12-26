"""Staff course screens in the content dashboard (same staff + 2FA rule as articles)."""

from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

import helpers
from library.dashboard import staff_required

from .forms import CourseForm, LessonFormSet
from .models import Course


def _forbidden(request):
    return render(request, "403.html", status=403)


@staff_required
def course_list(request):
    if not request.user.has_perm("courses.view_course"):
        return _forbidden(request)
    courses = Course.objects.annotate(lesson_count=Count("lesson", distinct=True), learner_count=Count("enrollments", distinct=True))
    return render(request, "dashboard/course_list.html", {"courses": courses})


@staff_required
def course_edit(request, pk=None):
    course = get_object_or_404(Course, pk=pk) if pk else None
    needed = "courses.change_course" if course else "courses.add_course"
    if not request.user.has_perm(needed):
        return _forbidden(request)
    form = CourseForm(request.POST or None, request.FILES or None, instance=course)
    lessons = LessonFormSet(request.POST or None, request.FILES or None, instance=course, prefix="lessons")
    if request.method == "POST" and form.is_valid() and lessons.is_valid():
        # Deleting a lesson needs its own permission, not just "change course"
        if any(f.cleaned_data.get("DELETE") and f.instance.pk for f in lessons.forms) and not request.user.has_perm("courses.delete_lesson"):
            return _forbidden(request)
        obj = form.save()
        lessons.instance = obj
        lessons.save()
        messages.success(request, _("Saved."))
        return redirect("dashboard:course_edit", pk=obj.pk)
    return render(request, "dashboard/course_form.html", {
        "form": form, "lessons": lessons, "course": course,
        "uploads_enabled": helpers.cloudinary_configured(),
    })


@staff_required
@require_POST
def course_delete(request, pk):
    course = get_object_or_404(Course, pk=pk)
    if not request.user.has_perm("courses.delete_course"):
        return _forbidden(request)
    course.delete()
    messages.success(request, _("Deleted."))
    return redirect("dashboard:course_list")
