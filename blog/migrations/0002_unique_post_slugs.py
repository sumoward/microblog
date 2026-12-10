import re

from django.db import migrations, models
from django.utils.text import slugify


def repair_slugs(apps, schema_editor):
    posts = apps.get_model("blog", "Post").objects.using(schema_editor.connection.alias)
    for post in posts.order_by("pk").iterator():
        slug = post.slug
        if re.fullmatch(r"[-\w]+", slug):
            keeper = (
                posts.filter(slug=slug)
                .order_by("-published", "pk")
                .values_list("pk", flat=True)
                .first()
            )
            if keeper == post.pk:
                continue

        base = slugify(post.title, allow_unicode=True)[:255] or "post"
        candidate = base
        index = 1
        while posts.exclude(pk=post.pk).filter(slug=candidate).exists():
            suffix = f"-{post.pk}-{index}"
            candidate = f"{base[:255 - len(suffix)]}{suffix}"
            index += 1
        posts.filter(pk=post.pk).update(slug=candidate)


class Migration(migrations.Migration):
    dependencies = [("blog", "0001_initial")]
    operations = [
        migrations.RunPython(repair_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="post",
            name="slug",
            field=models.SlugField(allow_unicode=True, blank=True, max_length=255, unique=True),
        ),
        migrations.AlterModelOptions(
            name="post",
            options={"ordering": ["-created_at", "title", "pk"]},
        ),
    ]
