from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.decorators import not_suspended, role_required

from .forms import ClaimForm, ItemForm, ListingFilterForm, RejectForm
from .listing import PER_PAGE, filter_items
from .models import Claim, Item, RejectionNotice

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


@not_suspended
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


@not_suspended
def item_edit(request, pk):
    """The owner edits a PENDING or OPEN post with the create form."""
    item = get_object_or_404(Item, pk=pk)
    if not item.is_visible_to(request.user):
        raise Http404("No item matches the given query.")
    try:
        item.check_can_edit(request.user)
    except ValidationError as error:
        messages.error(request, _error_message(error))
        return redirect(item)
    if request.method == "POST":
        form = ItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            was_open = item.status == Item.Status.OPEN
            try:
                item.edit(request.user, **form.cleaned_data)
            except ValidationError as error:
                messages.error(request, _error_message(error))
            else:
                messages.success(
                    request,
                    "Changes saved. Your post is back in review and will be public "
                    "again once approved."
                    if was_open
                    else "Changes saved. Your post is still waiting for review.",
                )
            return redirect(item)
    else:
        form = ItemForm(instance=item)
    return render(request, "items/item_form.html", {"form": form, "item": item})


@require_POST
@login_required
def item_delete(request, pk):
    item = get_object_or_404(Item, pk=pk)
    if not item.is_visible_to(request.user):
        raise Http404("No item matches the given query.")
    title = item.title
    try:
        item.delete_by(request.user)
    except ValidationError as error:
        messages.error(request, _error_message(error))
        return redirect(item)
    messages.success(request, f"Deleted “{title}”.")
    return redirect("items:my_posts")


def item_detail(request, pk):
    item = get_object_or_404(Item.objects.select_related("owner"), pk=pk)
    if not item.is_visible_to(request.user):
        raise Http404("No item matches the given query.")
    user = request.user
    is_moderator = user.is_authenticated and user.role in MODERATORS
    # Suspended users can still settle their posts, but not add or change content.
    is_suspended = user.is_authenticated and user.is_suspended
    is_owner = user == item.owner
    is_admin = user.is_authenticated and user.role == Role.ADMIN
    # Claimant identity and the private note are only for the poster and the Admin.
    can_manage_claim = is_owner or is_admin
    my_claim = None
    if user.is_authenticated and not is_owner:
        my_claim = item.claims.filter(claimant=user).first()
    context = {
        "item": item,
        "is_owner": is_owner,
        "can_moderate": (
            is_moderator
            and item.status == Item.Status.PENDING
            and not is_owner
            and not is_suspended
        ),
        "reject_form": RejectForm(),
        "active_claim": (
            item.active_claim
            if can_manage_claim and item.status == Item.Status.CLAIMED
            else None
        ),
        "my_claim": my_claim,
        "can_claim": (
            user.is_authenticated
            and not is_owner
            and item.status == Item.Status.OPEN
            and not is_suspended
            and not (my_claim and my_claim.status == Claim.Status.REJECTED)
        ),
        "claim_form": ClaimForm(),
        "can_edit": is_owner and item.can_be_edited and not is_suspended,
        "can_report": not is_owner and not is_suspended,
        "can_delete": user.is_authenticated and _allowed(item.check_can_delete, user),
    }
    return render(request, "items/item_detail.html", context)


def _allowed(check, user):
    """True if an Item check_can_* rule lets this user act."""
    try:
        check(user)
    except ValidationError:
        return False
    return True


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
@not_suspended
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
@not_suspended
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
    """The user's own posts (including pending ones), claims waiting on them,
    and rejection notices."""
    items = request.user.items.prefetch_related("tags")
    notices = request.user.rejection_notices.filter(dismissed=False)
    needs_action = Claim.objects.filter(
        item__owner=request.user, status=Claim.Status.ACTIVE
    ).select_related("item", "claimant")
    return render(
        request,
        "items/my_posts.html",
        {"items": items, "notices": notices, "needs_action": needs_action},
    )


@require_POST
@login_required
def dismiss_notice(request, pk):
    notice = get_object_or_404(RejectionNotice, pk=pk, recipient=request.user)
    notice.dismissed = True
    notice.save(update_fields=["dismissed"])
    messages.info(request, "Notice dismissed.")
    return redirect("items:my_posts")


@login_required
def my_claims(request):
    """Every claim the user has made, with its status."""
    claims = request.user.claims.select_related("item")
    return render(request, "items/my_claims.html", {"claims": claims})


def _run_item_action(request, item, action, success_message):
    """Call an Item lifecycle method, flash the outcome and go back to the item."""
    try:
        action()
    except ValidationError as error:
        messages.error(request, _error_message(error))
    else:
        messages.success(request, success_message)
    return redirect(item)


@require_POST
@not_suspended
def item_claim(request, pk):
    item = get_object_or_404(Item, pk=pk)
    if not item.is_visible_to(request.user):
        raise Http404("No item matches the given query.")
    return _run_item_action(
        request,
        item,
        lambda: item.claim(request.user, request.POST.get("message", "")),
        "Your claim was sent. The poster will see your note and can reach out.",
    )


@require_POST
@login_required
def item_reject_claim(request, pk):
    item = get_object_or_404(Item, pk=pk)
    return _run_item_action(
        request,
        item,
        lambda: item.reject_claim(request.user),
        "Claim rejected. The item is open again.",
    )


@require_POST
@login_required
def item_mark_returned(request, pk):
    item = get_object_or_404(Item, pk=pk)
    return _run_item_action(
        request,
        item,
        lambda: item.mark_returned(request.user),
        f"Marked “{item.title}” as returned.",
    )
