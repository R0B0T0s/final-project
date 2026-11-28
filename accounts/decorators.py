from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.utils import dateformat, timezone


def not_suspended(view):
    """Allow only logged-in users who aren't currently suspended.

    Visitors are sent to log in; suspended users are told why and sent back to
    Browse, with nothing changed.
    """

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.user.is_suspended:
            messages.error(request, suspension_message(request.user))
            return redirect("items:list")
        return view(request, *args, **kwargs)

    return login_required(wrapper)


def suspension_message(user):
    if user.is_permanently_suspended:
        until = "permanently"
    else:
        end = dateformat.format(
            timezone.localtime(user.suspended_until), "M j, Y g:i A"
        )
        until = f"until {end}"
    return (
        f"Your account is suspended {until}. You can still browse and settle "
        "your existing posts, but you can't add or change anything."
    )


def role_required(*roles):
    """Allow only logged-in users whose role is one of `roles`.

    Visitors are sent to log in; logged-in users with another role get 403.
    """

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.user.role not in roles:
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return login_required(wrapper)

    return decorator
