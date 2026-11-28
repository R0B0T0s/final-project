from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.decorators import role_required

from .forms import ItemForm, ListingFilterForm, RejectForm
from .listing import PER_PAGE, filter_items
from .models import Item, RejectionNotice

Role = get_user_model().Role
MODERATORS = (Role.FACULTY, Role.ADMIN)


def _error_message(error):
    return " ".join(error.messages)


def item_list(request):
    """Public Browse page: search, filter, sort and paginate approved items.

    HTMX requests from the filter form get only the results partial; normal
    requests (and HTMX history restores) get the full page around it.
    """
    form = ListingFilterForm(request.GET)
    page_obj = Paginator(filter_items(form), PER_PAGE).get_page(request.GET.get("page"))
    context = {"form": form, "page_obj": page_obj}
    if request.htmx and not request.htmx.history_restore_request:
        return render(request, "items/partials/results.html", context)
    return render(request, "items/item_list.html", context)


@login_required
def item_create(request):
    """Post a Lost or Found item. New posts wait for review (PENDING)."""
    if request.method == "POST":
        form = ItemForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save(commit=False)
            item.owner = request.user
            item.status = Item.Status.PENDING
            item.save()
            form.save_m2m()
            messages.success(
                request, "Thanks! Your post was submitted and is waiting for review."
            )
            return redirect(item)
    else:
        form = ItemForm()
    return render(request, "items/item_form.html", {"form": form})


def item_detail(request, pk):
    item = get_object_or_404(Item.objects.select_related("owner"), pk=pk)
    if not item.is_visible_to(request.user):
        raise Http404("No item matches the given query.")
    user = request.user
    is_moderator = user.is_authenticated and user.role in MODERATORS
    context = {
        "item": item,
        "can_moderate": (
            is_moderator and item.status == Item.Status.PENDING and user != item.owner
        ),
        "reject_form": RejectForm(),
    }
    return render(request, "items/item_detail.html", context)


@role_required(*MODERATORS)
def review_queue(request):
    """Pending posts, oldest first, for Faculty and the Admin to review."""
    items = (
        Item.objects.filter(status=Item.Status.PENDING)
        .select_related("owner")
        .prefetch_related("tags")
        .order_by("created_at", "pk")
    )
    return render(
        request,
        "items/review_queue.html",
        {"items": items, "reject_form": RejectForm(auto_id=False)},
    )


@require_POST
@role_required(*MODERATORS)
def item_approve(request, pk):
    item = get_object_or_404(Item, pk=pk)
    try:
        item.approve(request.user)
    except ValidationError as error:
        messages.error(request, _error_message(error))
    else:
        messages.success(request, f"Approved “{item.title}”. It is now public.")
    next_url = request.POST.get("next")
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}
    ):
        return redirect(next_url)
    return redirect("items:review_queue")


@require_POST
@role_required(*MODERATORS)
def item_reject(request, pk):
    item = get_object_or_404(Item, pk=pk)
    title = item.title
    try:
        item.reject(request.user, request.POST.get("reason", ""))
    except ValidationError as error:
        messages.error(request, _error_message(error))
    else:
        messages.success(request, f"Rejected “{title}”. The poster has been told why.")
    # A rejected post no longer exists, so always go back to the queue.
    return redirect("items:review_queue")


@login_required
def my_posts(request):
    """The user's own posts (including pending ones) and rejection notices."""
    items = request.user.items.prefetch_related("tags")
    notices = request.user.rejection_notices.filter(dismissed=False)
    return render(request, "items/my_posts.html", {"items": items, "notices": notices})


@require_POST
@login_required
def dismiss_notice(request, pk):
    notice = get_object_or_404(RejectionNotice, pk=pk, recipient=request.user)
    notice.dismissed = True
    notice.save(update_fields=["dismissed"])
    messages.info(request, "Notice dismissed.")
    return redirect("items:my_posts")
