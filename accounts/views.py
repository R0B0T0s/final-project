from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render

from .decorators import role_required
from .forms import SignupForm
from .models import InviteCode, User


def signup(request):
    """Create a Student account and log the new user straight in."""
    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request, f"Welcome, {user.username}! Your account is ready."
            )
            return redirect("items:list")
    else:
        form = SignupForm()
    return render(request, "registration/signup.html", {"form": form})


@role_required(User.Role.ADMIN)
def invite_codes(request):
    """Admin page: list invite codes and generate a new one (POST)."""
    if request.method == "POST":
        code = InviteCode.objects.create(created_by=request.user)
        messages.success(request, f"New invite code: {code.code}")
        return redirect("accounts:invites")
    codes = InviteCode.objects.select_related("used_by")
    return render(request, "accounts/invite_codes.html", {"codes": codes})
