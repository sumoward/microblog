from django.urls import re_path

from . import views

app_name = "blog"

urlpatterns = [
    re_path(r"^$", views.PostListView.as_view(), name="list"),
    re_path(r"^(?P<slug>[\w-]+)/$", views.PostDetailView.as_view(), name="detail"),
]
