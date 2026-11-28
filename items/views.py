from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ItemForm
from .models import Item


def item_list(request):
    """Public Browse page. Placeholder until listings arrive in later phases."""
    return render(request, "items/item_list.html")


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
    return render(request, "items/item_detail.html", {"item": item})


@login_required
def my_posts(request):
    """The user's own posts, including ones still waiting for review."""
    items = request.user.items.prefetch_related("tags")
    return render(request, "items/my_posts.html", {"items": items})
