from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect, render
from django_htmx.http import HttpResponseClientRedirect

from . import services
from .forms import EmailForm


def logout_btn_hx_view(request):
    if not request.htmx:
        return redirect("/")
    if request.method == "POST":
        request.session.pop("email_id", None)
        return HttpResponseClientRedirect("/")
    return render(request, "emails/hx/logout-btn.html", {})


def email_token_login_view(request):
    if not request.htmx:
        return redirect("/")
    template_name = "emails/hx/form.html"
    form = EmailForm(request.POST or None)
    context = {
        "form": form,
        "message": "",
        "error": "",
        "show_form": not request.session.get("email_id"),
    }
    if form.is_valid():
        email_val = form.cleaned_data.get("email")
        _obj, sent, error = services.start_verification_event(email_val)
        if sent:
            context["form"] = EmailForm()
            context["message"] = (
                f"Success! Check your inbox for a login link from {settings.EMAIL_ADDRESS}."
            )
        else:
            context["error"] = error
    return render(request, template_name, context)


def verify_email_token_view(request, token, *args, **kwargs):
    did_verify, msg, email_obj = services.verify_token(token)
    if not did_verify:
        request.session.pop("email_id", None)
        messages.error(request, msg)
        return redirect("login_page")
    # New session id on login (prevents session fixation)
    request.session.cycle_key()
    request.session["email_id"] = f"{email_obj.id}"
    messages.success(request, msg)
    return redirect("course_list")


def login_page_view(request):
    """Page that hosts the HTMX email-login form (or the logout button)."""
    return render(request, "emails/login.html", {})
