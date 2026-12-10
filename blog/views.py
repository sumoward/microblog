from django.views.generic import DetailView, ListView

from .models import Post


class PublishedPostsMixin:
    def get_queryset(self):
        return self.model.objects.live().select_related("author")


class PostListView(PublishedPostsMixin, ListView):
    model = Post
    paginate_by = 20


class PostDetailView(PublishedPostsMixin, DetailView):
    model = Post
