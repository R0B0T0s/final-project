from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.utils import timezone

from .models import AccountReport, InviteCode, User


class SignupForm(UserCreationForm):
    """Username + password. A valid invite code makes the account Faculty."""

    invite_code = forms.CharField(
        required=False,
        max_length=32,
        help_text="Faculty only: enter the code the Admin gave you. "
        "Leave blank to sign up as a Student.",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"

    def clean_invite_code(self):
        """Blank means Student; otherwise return the matching unused code."""
        code = self.cleaned_data["invite_code"].strip()
        if not code:
            return None
        invite = InviteCode.objects.filter(code=code, used_at__isnull=True).first()
        if invite is None:
            raise forms.ValidationError(
                "This invite code is invalid or has already been used. "
                "Ask the Admin for a new one."
            )
        return invite

    @transaction.atomic
    def save(self, commit=True):
        invite = self.cleaned_data.get("invite_code")
        user = super().save(commit=False)
        if invite:
            user.role = User.Role.FACULTY
        if commit:
            user.save()
            if invite:
                invite.used_by = user
                invite.used_at = timezone.now()
                invite.save(update_fields=["used_by", "used_at"])
        return user


class ReportForm(forms.Form):
    """Why a user is reporting another account (seen only by the Admin)."""

    reason = forms.CharField(
        label="Why are you reporting this account?",
        help_text="Only the Admin sees this. Describe what happened.",
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 4}),
    )


class SuspendForm(forms.Form):
    """The Admin's fixed choice of suspension length."""

    duration = forms.ChoiceField(
        choices=AccountReport.Duration.choices,
        widget=forms.Select(
            attrs={"class": "form-select form-select-sm", "aria-label": "Duration"}
        ),
    )
