from .models import Claim


def nav_badge(request):
    """The "My posts (N)" count shown in the side menu on every page: the
    user's items with an active claim plus their undismissed rejection notices.
    """
    user = request.user
    if not user.is_authenticated:
        return {"my_posts_badge": 0}
    claimed = user.items.filter(claims__status=Claim.Status.ACTIVE).count()
    notices = user.rejection_notices.filter(dismissed=False).count()
    return {"my_posts_badge": claimed + notices}
