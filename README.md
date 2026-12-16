# Lacrei DevOps Challenge

## Health API

A minimal Django API with a single `GET /health` endpoint. A successful request
returns:

```json
{"status": "ok"}
```

### Run locally

Use Python 3.13, create and activate a virtual environment, then install the
dependencies:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"
export DJANGO_DEBUG=true
python manage.py runserver
```

Check the endpoint at <http://127.0.0.1:8000/health>.

### Run tests

```bash
DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')" \
  python manage.py test
```

### Run with Docker

```bash
docker build -t lacrei-health-api:local .
export DJANGO_SECRET_KEY="$(python3.13 -c 'import secrets; print(secrets.token_urlsafe(50))')"
docker run --name lacrei-health-api --rm \
  --env DJANGO_SECRET_KEY \
  --env DJANGO_DEBUG=false \
  -p 8000:8000 \
  lacrei-health-api:local
```

In another terminal, check the endpoint and view the container logs:

```bash
curl http://127.0.0.1:8000/health
docker logs lacrei-health-api
```

## Project journal

### Container direction

For the container, I chose the pinned `python:3.13.18-alpine3.25` image and
Gunicorn instead of Django's development server. Alpine keeps the starting image
compact, and Gunicorn serves the API as a WSGI application. Alpine uses musl;
the first build confirmed that the pinned Django and Gunicorn dependencies
install without extra build tools.

The first runtime test exposed a permissions issue: Gunicorn needed a writable
home directory for its control socket. I created `/home/app` for the non-root
user, rebuilt the image, and confirmed that the `/health` endpoint responds
successfully and Docker reports the container as healthy.

The local Docker CLI emitted a deprecation warning because it used the legacy
image builder; the build still succeeded. The CI workflow should use Buildx
rather than relying on that deprecated builder.

The `.dockerignore` keeps `.env` files, the local database, `.git/`, `.venv/`,
and generated caches out of the build context, while retaining the requirements
and application source. I also checked that these local and potentially
sensitive files are absent from the built image.

The image runs as the non-root `app` user, and Gunicorn sends access and error
logs to the container output streams. This is a working local challenge image,
not yet a production deployment. Django requires `DJANGO_SECRET_KEY` at
startup; the local commands generate a temporary key and pass it at runtime,
so no key is baked into the image or committed to Git.

`DEBUG` is read from `DJANGO_DEBUG` and defaults to `false`. Keeping it
environment-driven lets local development enable detailed error pages without
changing or committing application code, while production remains off by
default and avoids exposing internal details. Set it to `true` only for local
development. Before deployment, `ALLOWED_HOSTS` and the remaining production
security settings still need to be configured for the target environment.

### Missing secret startup check

The test suite now starts `manage.py check` in a separate process with
`DJANGO_SECRET_KEY` removed, then verifies that startup fails with the expected
configuration message. A separate process is needed because Django loads its
settings before running the regular test cases. All three tests pass inside the
Python 3.13 image when the test runner receives a temporary key; no `.env` file
is required.

### Ruff setup

Ruff 0.17.7 is installed as a development dependency, and its configuration
targets Python 3.13. `ruff check .` passes with the selected E and F rule groups.
Linting and format checking were chosen for CI.`ruff check .` passes and
`ruff format --check .` confirms that all nine Python files are formatted. The
formatter was run in check-only mode and did not modify any files.
