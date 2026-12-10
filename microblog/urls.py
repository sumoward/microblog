from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

from . import views

urlpatterns = [
    # Examples:
    # path("", microblog.views.home, name="home"),
    # path("microblog/", include("microblog.foo.urls")),
    path("", views.HomepageView.as_view(), name="home"),
    path("blog/", include("blog.urls", namespace="blog")),

    path("admin/", admin.site.urls),
]

urlpatterns += [
    re_path(r"^static/(.*)$", serve, {
        "document_root": settings.STATIC_ROOT
    }),
]
