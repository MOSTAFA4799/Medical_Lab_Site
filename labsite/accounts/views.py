"""Second factor for staff: TOTP codes from an authenticator app (Google Authenticator, Aegis, ...)."""

import base64

import qrcode
import qrcode.image.svg
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django_otp import login as otp_login
from django_otp.plugins.otp_totp.models import TOTPDevice

from .forms import JoinForm, too_many_applications


class CodeForm(forms.Form):
    code = forms.CharField(label="Code", max_length=6, min_length=6,
                           widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "one-time-code"}))


def join(request):
    if request.method == "POST" and too_many_applications(request):
        return render(request, "accounts/join.html", {"form": JoinForm(), "limited": True}, status=429)
    form = JoinForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("accounts:join_done")
    return render(request, "accounts/join.html", {"form": form})


def join_done(request):
    return render(request, "accounts/join_done.html")


@login_required
def after_login(request):
    from library.workflow import has_workflow_role

    return redirect("dashboard:home" if has_workflow_role(request.user) else "writer:home")


def _qr_data_uri(url):
    svg = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage).to_string()
    return "data:image/svg+xml;base64," + base64.b64encode(svg).decode()


@login_required
def otp(request):
    user = request.user
    if not user.is_staff:
        return redirect("/")
    nxt = request.GET.get("next") or request.POST.get("next") or reverse("dashboard:home")
    if not url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        nxt = reverse("dashboard:home")
    confirmed = TOTPDevice.objects.filter(user=user, confirmed=True).first()
    device = confirmed or TOTPDevice.objects.filter(user=user, confirmed=False).first() \
        or TOTPDevice.objects.create(user=user, name="authenticator", confirmed=False)
    form = CodeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if device.verify_token(form.cleaned_data["code"]):
            if not device.confirmed:
                device.confirmed = True
                device.save(update_fields=["confirmed"])
            otp_login(request, device)
            return redirect(nxt)
        form.add_error("code", _("That code is not valid. Check the time on your phone and try again."))
    ctx = {"form": form, "next": nxt, "setup": not confirmed}
    if not confirmed:
        ctx["qr"] = _qr_data_uri(device.config_url)
    return render(request, "accounts/otp.html", ctx)
