# Microblog

A small, single-site microblog built on Django 6.1. Readers can browse
published posts without an account. Editors use Django admin to write and
control which posts appear on the public site.

## Run locally

With Python 3.15.3 (the version pinned in `.python-version`):

```sh
python3.15 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
export DJANGO_DEBUG=1
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open <http://127.0.0.1:8000/> for the site,
<http://127.0.0.1:8000/blog/> for posts, or
<http://127.0.0.1:8000/admin/> to publish. In **Blog → Posts**, choose an
author, enter a title and plain-text content, and check **Published** to make
it visible. Uncheck it to keep the post private. Leave **Slug** blank to
generate it automatically; changing the slug of a published post changes its URL.

SQLite is used if `DATABASE_URL` is unset. In debug mode only, the app
generates a temporary secret key if none is supplied; set a stable key locally
if you want admin sessions to survive restarts.

## Test and lint

```sh
ruff check --select E4,E7,E9,F,I .
DJANGO_DEBUG=1 python manage.py makemigrations --check --dry-run
DJANGO_DEBUG=1 python manage.py test
```

GitHub Actions runs the same checks on the pinned Python version using SQLite.

## Deploy

Use PostgreSQL for a hosted deployment, a TLS-terminating proxy or load
balancer, and Gunicorn for the WSGI process. Install `requirements.txt` in
the production environment, rather than the developer dependencies.

| Environment variable | Production value |
| --- | --- |
| `DJANGO_SECRET_KEY` | A stable, unique, randomly generated secret from your host's secret store. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames that serve the app, e.g. `blog.example.com`. No schemes or paths. |
| `DJANGO_DEBUG` | Leave unset or set to `0`. Setting it to `1` relaxes security for local use only. |
| `DATABASE_URL` | A PostgreSQL URL, e.g. `postgresql://USER:PASSWORD@HOST:5432/DB?sslmode=require` for a hosted TLS endpoint. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Leave unset for same-origin usage. If necessary, list exact trusted origins including `https://`, separated by commas. |
| `DJANGO_TRUST_PROXY` | Set to `1` only when the app is reachable exclusively through a trusted proxy that strips incoming `X-Forwarded-Proto` and sets it to the actual request scheme. |

In production, HTTP redirects to HTTPS, HSTS applies to the app's hostname,
and both the session and CSRF cookies require HTTPS. If your proxy terminates
TLS, configure the forwarded protocol before routing requests to the app to
avoid a redirect loop.

The deployment check warns that HSTS does not cover subdomains and is not
preloaded. Both are left off so deploying this app does not impose HTTPS on
unrelated subdomains or opt the domain into browser preload lists.

```sh
python manage.py check --deploy
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn microblog.wsgi:application --bind "0.0.0.0:${PORT:-8000}"
```

Run migrations as a release step, not from every web worker. Run
`collectstatic` during build or deployment so WhiteNoise can serve the site
and admin assets. The included `Procfile` supplies the Gunicorn web start
command for platforms that use a Procfile. Back up the database before
releases that change the schema.

### Moving data from the South version

If your database is already on the native Django migrations from this
repository, back it up and run `python manage.py migrate` as usual.

Do not point the updated app directly at a live Django 1.5/South database.
Back it up first. Rehearse exporting users and posts from a copy of the
legacy database and importing them into a fresh database, keeping post-author
references intact. Import post data after applying migrations through
`blog.0001_initial` and before applying `blog.0002_unique_post_slugs`. The
second migration preserves valid, distinct slugs and repairs blank or invalid
slugs. If multiple posts used the same slug, it preserves the URL for the
lowest-ID published post, or the lowest-ID draft if none are published.
Verify post URLs, draft visibility, and staff logins before switching traffic.
Rotate the old checked-in Django secret and reset legacy staff passwords
as needed before going live.

If rehearsing an in-place upgrade on a restored copy instead, you may need
`python manage.py migrate --fake-initial`. Use it only after checking that the
legacy tables match their corresponding initial migrations; Django does not
verify that their schemas match. If the copy has duplicate rows with the same
`django_site.domain`, resolve those duplicates before applying
`sites.0002_alter_domain_unique`.

## Documentation

- [Wiki seed pages](wiki/Home.md), including [AI Lessons Learned](wiki/AI-Lessons-Learned.md) — to be published to the GitHub wiki
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)

## Licence

MIT — see [LICENSE](LICENSE).
