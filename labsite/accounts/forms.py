from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.cache import cache
from django.db import transaction
from django.utils.translation import gettext_lazy as _

from analytics.utils import client_ip

from .models import ContributorApplication, NewAccount

MAX_APPLICATIONS_PER_HOUR = 5


def too_many_applications(request):
    """Simple per-address throttle against form spam."""
    key = f"join:{client_ip(request)}"
    cache.add(key, 0, 3600)
    return cache.incr(key) > MAX_APPLICATIONS_PER_HOUR


class UserLoginForm(AuthenticationForm):
    username = forms.CharField(label=_("Username"))


class JoinForm(UserCreationForm):
    specialty = forms.CharField(label=_("Specialty and qualification"), max_length=200)
    profile_url = forms.URLField(label=_("LinkedIn or CV link (optional)"), required=False)
    motivation = forms.CharField(label=_("What would you like to write about?"), max_length=1000,
                                 widget=forms.Textarea(attrs={"rows": 4}))
    accept_terms = forms.BooleanField(label=_("I have read the writing rules and agree to them"))
    website = forms.CharField(required=False, label="Website")  # honeypot: humans never see it

    class Meta:
        model = NewAccount
        fields = ["first_name", "email", "user_name"]
        labels = {"first_name": _("Full name"), "user_name": _("Username")}

    def clean_email(self):
        email = NewAccount.objects.normalize_email(self.cleaned_data["email"])
        if NewAccount.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(_("An account with this email already exists."))
        return email

    def clean(self):
        data = super().clean()
        if data.get("website"):
            raise forms.ValidationError(_("The form could not be sent."))
        return data

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_active = False  # cannot sign in until an admin approves
        user.save()
        ContributorApplication.objects.create(
            user=user, specialty=self.cleaned_data["specialty"],
            profile_url=self.cleaned_data["profile_url"], motivation=self.cleaned_data["motivation"])
        return user
