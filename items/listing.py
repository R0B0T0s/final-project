"""Public listing query: search, filter and sort from the filter form."""

from django.db.models import Q
from django.db.models.functions import Lower

from .forms import ListingFilterForm
from .models import Item

PER_PAGE = 12

SORT_ORDERS = {
    "newest": ["-created_at", "-pk"],
    "oldest": ["created_at", "pk"],
    "date": ["-date", "-created_at", "-pk"],
    "title": [Lower("title"), "pk"],
}


def search_q(text):
    """Whole-phrase, case-insensitive match on title, description and the
    location *label* (so "library" finds items whose location is Library)."""
    text = text.strip()
    if not text:
        return Q()
    matching_locations = [
        code for code, label in Item.Location.choices if text.lower() in label.lower()
    ]
    return (
        Q(title__icontains=text)
        | Q(description__icontains=text)
        | Q(location__in=matching_locations)
    )


def filter_items(form):
    """Approved items narrowed and ordered by a ListingFilterForm.

    Pending posts are never listed, whatever the status filter says.
    """
    items = Item.objects.exclude(status=Item.Status.PENDING)

    status = form.value("status")
    if status != ListingFilterForm.STATUS_ALL:
        items = items.filter(status=status)
    if form.value("type"):
        items = items.filter(type=form.value("type"))
    if form.value("location"):
        items = items.filter(location=form.value("location"))
    items = items.filter(search_q(form.value("q")))
    tags = form.value("tag")
    if tags:
        # Any selected tag (OR); distinct() drops rows duplicated by the join.
        items = items.filter(tags__name__in=tags).distinct()

    return items.order_by(*SORT_ORDERS[form.value("sort")]).prefetch_related("tags")
