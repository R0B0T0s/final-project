from django.urls import path

from . import views

app_name = "items"

urlpatterns = [
    path("", views.item_list, name="list"),
    path("items/new/", views.item_create, name="create"),
    path("items/<int:pk>/", views.item_detail, name="detail"),
    path("items/<int:pk>/edit/", views.item_edit, name="edit"),
    path("items/<int:pk>/delete/", views.item_delete, name="delete"),
    path("items/<int:pk>/approve/", views.item_approve, name="approve"),
    path("items/<int:pk>/reject/", views.item_reject, name="reject"),
    path("items/<int:pk>/claim/", views.item_claim, name="claim"),
    path("items/<int:pk>/claim/reject/", views.item_reject_claim, name="reject_claim"),
    path("items/<int:pk>/returned/", views.item_mark_returned, name="mark_returned"),
    path("review/", views.review_queue, name="review_queue"),
    path("my/posts/", views.my_posts, name="my_posts"),
    path("my/claims/", views.my_claims, name="my_claims"),
    path("notices/<int:pk>/dismiss/", views.dismiss_notice, name="dismiss_notice"),
]
