from django.urls import path

from . import views

app_name = "items"

urlpatterns = [
    path("", views.item_list, name="list"),
    path("my/posts/", views.my_posts, name="my_posts"),
]
