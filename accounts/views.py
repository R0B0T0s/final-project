from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render

from .forms import SignupForm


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
