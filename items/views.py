from django.shortcuts import render


def item_list(request):
    """Public Browse page. Placeholder until listings arrive in later phases."""
    return render(request, "items/item_list.html")
