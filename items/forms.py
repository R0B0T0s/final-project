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


class ClaimForm(forms.Form):
    """A claimant's private note: visible only to the poster and the Admin."""

    message = forms.CharField(
        label="Private note to the poster",
        help_text=(
            "Describe something only the owner (or finder) would know, and say "
            "how to reach you. Only the poster and the Admin can read this."
        ),
        widget=forms.Textarea(
            attrs={"class": "form-control", "rows": 3, "required": True}
        ),
    )


class ListingFilterForm(forms.Form):
    """The Browse page's filter panel and sort dropdown (all GET parameters).

    Every field is optional; an unknown value for one field is simply ignored
    (it falls back to that field's default) instead of failing the page.
    """

    STATUS_ALL = "ALL"
    STATUS_CHOICES = [
        (Item.Status.OPEN, "Open"),
        (Item.Status.CLAIMED, "Claimed"),
        (Item.Status.RETURNED, "Returned"),
        (STATUS_ALL, "All"),
    ]
    SORT_CHOICES = [
        ("newest", "Recently posted"),
        ("oldest", "Oldest posted"),
        ("date", "Date lost / found"),
        ("title", "Title A–Z"),
    ]
    DEFAULTS = {"status": Item.Status.OPEN, "sort": "newest"}

    q = forms.CharField(
        required=False,
        label="Search",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "type": "search",
                "placeholder": "Search title, description, place…",
                "aria-label": "Search",
            }
        ),
    )
    type = forms.ChoiceField(
        required=False,
        choices=[("", "Lost & Found")] + Item.Type.choices,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    tag = forms.MultipleChoiceField(
        required=False,
        label="Category",
        widget=forms.CheckboxSelectMultiple(attrs={"class": "form-check-input"}),
    )
    location = forms.ChoiceField(
        required=False,
        choices=[("", "Anywhere on campus")] + Item.Location.choices,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    status = forms.ChoiceField(
        required=False,
        choices=STATUS_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    sort = forms.ChoiceField(
        required=False,
        choices=SORT_CHOICES,
        widget=forms.Select(
            attrs={"class": "form-select form-select-sm", "aria-label": "Sort by"}
        ),
    )

    def __init__(self, params, *args, **kwargs):
        data = params.copy()
        for name, value in self.DEFAULTS.items():
            if not data.get(name):
                data[name] = value
        super().__init__(data, *args, **kwargs)
        names = Tag.objects.values_list("name", flat=True)
        self.fields["tag"].choices = [(name, name) for name in names]

    def value(self, name):
        """The cleaned value for one field, or its default if it was invalid."""
        self.is_valid()
        if name in self.cleaned_data:
            return self.cleaned_data[name]
        return self.DEFAULTS.get(name, self.fields[name].to_python(None))
