from django.contrib.auth.decorators import login_required
from django.shortcuts import render


def item_list(request):
    """Public Browse page. Placeholder until listings arrive in later phases."""
    return render(request, "items/item_list.html")


@login_required
def my_posts(request):
    """The user's own posts. Placeholder until posting arrives in Phase 4."""
    return render(request, "items/my_posts.html")
