from django.contrib import messages
from django.contrib.auth import login
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render, resolve_url
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .decorators import not_suspended, role_required
from .forms import ReportForm, SignupForm, SuspendForm
from .models import AccountReport, InviteCode, User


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


def _safe_next(request, fallback):
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}
    ):
        return next_url
    return fallback


@not_suspended
def report_user(request, pk):
    """Report an account to the Admin, with a required reason."""
    reported = get_object_or_404(User, pk=pk)
    back = _safe_next(request, "items:list")
    if reported == request.user:
        messages.error(request, "You can't report your own account.")
        return redirect(back)
    form = ReportForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            AccountReport.file(request.user, reported, form.cleaned_data["reason"])
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(
                request, f"Thanks. The Admin will review your report on {reported}."
            )
            return redirect(back)
    return render(
        request,
        "accounts/report_form.html",
        {
            "form": form,
            "reported": reported,
            "next": back,
            "cancel_url": resolve_url(back),
        },
    )


@role_required(User.Role.ADMIN)
def reports(request):
    """Admin page: pending reports to review (oldest first) and recent outcomes."""
    pending = AccountReport.objects.filter(
        status=AccountReport.Status.PENDING
    ).select_related("reporter", "reported")
    reviewed = (
        AccountReport.objects.exclude(status=AccountReport.Status.PENDING)
        .select_related("reporter", "reported", "reviewed_by")
        .order_by("-reviewed_at", "-pk")[:20]
    )
    return render(
        request,
        "accounts/reports.html",
        {"pending": pending, "reviewed": reviewed, "suspend_form": SuspendForm()},
    )


@require_POST
@role_required(User.Role.ADMIN)
def review_report(request, pk):
    """Admin dismisses a report, or suspends the reported account."""
    report = get_object_or_404(AccountReport.objects.select_related("reported"), pk=pk)
    who = report.reported.username
    try:
        if request.POST.get("action") == "suspend":
            report.suspend(request.user, request.POST.get("duration"))
            message = f"Suspended {who} ({report.get_duration_display().lower()})."
        else:
            report.dismiss(request.user)
            message = f"Dismissed the report on {who}."
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, message)
    return redirect("accounts:reports")
