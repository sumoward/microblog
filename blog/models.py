from uuid import uuid4

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class PostManager(models.Manager):
    def live(self):
        return self.get_queryset().filter(published=True)


class Post(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True, editable=False)
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, blank=True, unique=True, allow_unicode=True)
    content = models.TextField()
    published = models.BooleanField(default=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="posts"
    )
    objects = PostManager()

    class Meta:
        ordering = ["-created_at", "title", "pk"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            using = kwargs.get("using") or self._state.db
            posts = type(self).objects.using(using).exclude(pk=self.pk)
            base = slugify(self.title, allow_unicode=True)[:255] or "post"
            self.slug = base
            while posts.filter(slug=self.slug).exists():
                self.slug = f"{base[:222]}-{uuid4().hex}"
            if kwargs.get("update_fields"):
                kwargs["update_fields"] = {*kwargs["update_fields"], "slug"}
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("blog:detail", kwargs={"slug": self.slug})