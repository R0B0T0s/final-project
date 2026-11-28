from django import forms
from django.utils import timezone

from .models import Item, Tag


class ItemForm(forms.ModelForm):
    """Create (and later edit) a Lost or Found post."""

    tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Categories",
        help_text="Optional. Tick any that fit.",
    )

    class Meta:
        model = Item
        fields = ["type", "title", "description", "location", "date", "photo", "tags"]
        widgets = {
            "type": forms.RadioSelect,
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "location": forms.Select(attrs={"class": "form-select"}),
            # A native date picker; the server still validates the value.
            "date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}, format="%Y-%m-%d"
            ),
            "photo": forms.ClearableFileInput(
                attrs={"class": "form-control", "accept": "image/*"}
            ),
        }
        help_texts = {
            "date": "The day you lost or found it.",
            "photo": "Optional. An image file up to 5 MB.",
        }
        error_messages = {
            "date": {"invalid": "Enter a real date (YYYY-MM-DD)."},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Drop the empty "---------" choice from the radio buttons.
        self.fields["type"].choices = Item.Type.choices
        # Stop the date picker offering future days (the model still checks).
        self.fields["date"].widget.attrs["max"] = timezone.localdate().isoformat()


class RejectForm(forms.Form):
    """A moderator's reason for rejecting a pending post (shown to the poster)."""

    reason = forms.CharField(
        widget=forms.Textarea(
            attrs={
                "class": "form-control form-control-sm",
                "rows": 2,
                "placeholder": "Reason (shown to the poster)",
                "aria-label": "Reason for rejecting",
                "required": True,
            }
        ),
    )
