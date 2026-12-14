# AI Lessons Learned — Microblog

This page captures what I learned while building, modernizing, and testing **microblog** with AI coding tools.

## Key Takeaways

- Upgrading an older Django tutorial project to Django 6.1 with AI worked best when paired with regression tests for URL routing and slug uniqueness.
- Preserving existing published links while repairing duplicate slugs showed why data-integrity constraints need explicit tests, not just migration runs.
- Replacing hardcoded `SECRET_KEY` values with environment configuration made the repo safe to publish.

## Workflow Notes

- I keep verification automated (unit tests, linters, or offline checks) so AI-assisted changes are validated objectively rather than by eye.
- I review security-sensitive paths—credentials, proxy headers, serialization, and file I/O—explicitly before publishing a repository.
