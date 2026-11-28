from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("signup/", views.signup, name="signup"),
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("invites/", views.invite_codes, name="invites"),
    path("<int:pk>/report/", views.report_user, name="report"),
    path("reports/", views.reports, name="reports"),
    path("reports/<int:pk>/", views.review_report, name="review_report"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
]
