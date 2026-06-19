# eLearning Platform

[![CI](https://github.com/callan-jackson/elearning-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/callan-jackson/elearning-platform/actions/workflows/ci.yml)

A full-stack Django learning-management platform with role-based access, real-time chat, background notifications and a REST API. Students enrol on courses, teachers manage content and assignments, and admins oversee the system — with live per-course discussion over WebSockets.

> Built for the University of London CM3035 *Advanced Web Development* module. Containerised with Docker and backed by a ~400-line automated test suite.

## Features

- **Role-based accounts** — student / teacher / admin, each with tailored dashboards and permissions (custom user model).
- **Course management** — create courses, upload validated materials, set assignments, and enrol students with capacity limits enforced via atomic transactions.
- **Real-time chat** — per-course discussion rooms over WebSockets (Django Channels + Redis), with authenticated access control.
- **Background notifications** — asynchronous notification delivery via Celery.
- **REST API** — Django REST Framework endpoints with custom permission classes and interactive Swagger docs (`drf-yasg`).
- **Course feedback** — star ratings and comments with validation against duplicate submissions.

## Tech stack

| Area | Technologies |
|------|--------------|
| Backend | Python, Django 3.2, Django REST Framework |
| Real-time / async | Django Channels, Redis, Celery, Daphne |
| Database | PostgreSQL |
| Frontend | Django templates, Bootstrap 4 (crispy-forms) |
| Infra | Docker, docker-compose, WhiteNoise, Gunicorn |
| Testing | Django test framework, coverage, factory-boy, faker |

## Architecture

Five Django apps keep concerns separated:

- `accounts` — custom user model, auth, profiles, role logic
- `courses` — courses, enrolment, materials, assignments, feedback
- `chat` — WebSocket consumers and discussion rooms
- `notifications` — Celery tasks for async notifications
- `api` — DRF serializers, viewsets and permission classes

## Running locally

### Option A — Docker (recommended)

```bash
cp .env.example .env        # then edit values
docker-compose up --build
```

### Option B — manual

Requires Python 3.9+, PostgreSQL and Redis running locally.

```bash
pip install -r requirements.txt
cp .env.example .env        # then edit values

python manage.py migrate --settings=elearning_platform.settings.base
python manage.py create_demo_data --settings=elearning_platform.settings.base
python manage.py runserver --settings=elearning_platform.settings.base
```

Then open:

- App — http://localhost:8000/
- Admin — http://localhost:8000/admin/
- API docs (Swagger) — http://localhost:8000/swagger/

### Demo accounts (seeded by `create_demo_data`)

These exist only in the local demo database — not real credentials.

- Admin — `admin` / `admin123`
- Teachers — `teacher1`–`teacher3` / `password123`
- Students — `student1`–`student6` / `password123`

## Tests

```bash
coverage run manage.py test --settings=elearning_platform.settings.base
coverage report
```

## Configuration

All secrets and environment-specific values are read from environment variables (see `.env.example`) — nothing sensitive is committed. Settings are split into `base`, local and `production` modules under `elearning_platform/settings/`.

## License

Released under the [MIT License](LICENSE).
