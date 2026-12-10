microblog
=========

from https://github.com/kennethlove/Getting-Started-With-Django

Requirements
------------

* Python 3.15.3 (pinned in .python-version)
* Django 6.1 (see requirements.txt)
* PostgreSQL in production (psycopg 3); SQLite works for local development


Local setup
-----------

    pyenv install -s 3.15.3          # or: uv python install 3.15
    python3.15 -m venv .venv
    .venv/bin/pip install -r requirements.txt

    export DATABASE_URL=sqlite:///$PWD/microblog.db    # or postgres://user:pass@host:5432/db
    export DJANGO_SECRET_KEY=change-me                  # required outside local dev
    export DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1     # comma separated, defaults to *

    .venv/bin/python manage.py migrate
    .venv/bin/python manage.py createsuperuser
    .venv/bin/python manage.py runserver

Pages: /, /blog/, /admin/

microblog/settings/local.py (optional, gitignored) is imported after base.py
for local overrides such as DEBUG = True.


Tests
-----

    DJANGO_SETTINGS_MODULE=microblog.settings.testing .venv/bin/python manage.py test


Heroku
------

    git push heroku master
    heroku config:set DJANGO_SECRET_KEY=... DJANGO_ALLOWED_HOSTS=yourapp.herokuapp.com
    heroku run python manage.py migrate
    heroku logs        # is your friend


Upgrading an existing (Django 1.5 + South) database
---------------------------------------------------

South has been replaced by Django's built-in migrations. The old South
migration was replaced by a native blog/migrations/0001_initial.py that
creates the same blog_post table. For a database that was created with
syncdb + South, run once:

    python manage.py migrate --fake-initial

This marks the initial migrations of auth, admin, contenttypes, sessions,
sites and blog as applied (their tables already exist) and applies the later
Django migrations normally. The old south_migrationhistory table is no
longer used and can be dropped.

sites.0002_alter_domain_unique adds a unique constraint on
django_site.domain. If the old database has several Site rows with the same
domain, remove or rename the duplicates first:

    SELECT domain, COUNT(*) FROM django_site GROUP BY domain HAVING COUNT(*) > 1;

New schema changes:

    python manage.py makemigrations blog
    python manage.py migrate
