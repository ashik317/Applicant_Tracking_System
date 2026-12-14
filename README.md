# Applicant Tracking System

Job portal and applicant tracking system (ATS) API, built with Django REST Framework.
Docker Compose runs the API, PostgreSQL, Redis, Celery worker, Celery Beat and Flower.

## Features

- JWT authentication, Google login, sign-up, password change and password reset
- Companies with departments, locations, documents and a team of recruiters
- Public job listing with search and filters
- Applications that move through a hiring pipeline, with a full history
- Interview scheduling with conflict checks and reminders
- Interview scorecards
- Private resume storage with permission-checked downloads
- In-app and email notifications
- Hiring reports: overview, per-job funnel, CSV export
- Swagger and ReDoc documentation

## Tech stack

| Part | Tools |
| --- | --- |
| API | Python 3.12, Django 5.2, Django REST Framework |
| Login | SimpleJWT, Google Sign-In |
| Database | PostgreSQL 16 |
| Cache and queue | Redis 7 |
| Background tasks | Celery, Celery Beat, Flower |
| API docs | drf-spectacular (Swagger, ReDoc) |
| Deployment | Docker Compose, Gunicorn, WhiteNoise |

## Setup

You need [Docker](https://docs.docker.com/get-docker/) with Docker Compose.

```bash
git clone https://github.com/ashik317/Applicant_Tracking_System.git
cd Applicant_Tracking_System

cp .env .env
```

Change the secrets in `.env` (see [Settings](#settings)), then start everything:

```bash
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
```

Migrations run when `web` starts. To stop everything, run `docker compose down`.

| URL | What |
| --- | --- |
| http://localhost:8000/swagger/ | Swagger UI |
| http://localhost:8000/redoc/ | ReDoc |
| http://localhost:8000/admin/ | Django admin |
| http://localhost:5555/ | Flower (login is `FLOWER_BASIC_AUTH`) |

With the default settings emails are printed in the worker log:
`docker compose logs -f worker`.

## Settings

All settings are in `.env`. Change at least the first two and `FLOWER_BASIC_AUTH`.

| Variable | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | Long random string; required when debug is off |
| `POSTGRES_PASSWORD` | Database password, fixed when the database is first created |
| `DJANGO_DEBUG` | `True` for development, `False` in production |
| `DJANGO_ALLOWED_HOSTS` | Host names the API answers to |
| `DJANGO_CORS_ALLOWED_ORIGINS` | Browser frontends that may call the API |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Addresses the admin is used from over HTTPS |
| `JWT_ACCESS_MINUTES` | Lifetime of an access token |
| `GOOGLE_CLIENT_IDS` | Turns on [Google login](#google-login) |
| `EMAIL_*` | Email delivery |
| `PASSWORD_RESET_URL` | Frontend page that the reset email links to |
| `FLOWER_BASIC_AUTH` | Flower login, as `user:password` |

## Roles

| Role | Can do |
| --- | --- |
| Candidate | Browse jobs, upload files, apply, withdraw, see their own applications and interviews |
| Recruiter | Everything for the companies they are a member of |
| Admin | Everything |

Anyone can sign up as a candidate or a recruiter; only an admin can create an admin or
change a role. A recruiter who creates a company becomes its first member and can
add other recruiters. Recruiters never see the applications of other companies.

## API

Objects are addressed by their `alias` (a UUID); departments and locations by `id`.
Send `Authorization: Bearer <access token>`. Swagger lists every field and filter.

| Endpoint | Purpose |
| --- | --- |
| `POST /token/`, `/token/refresh/`, `/token/verify/`, `/token/blacklist/` | Log in, refresh, verify, log out |
| `POST /google-login/` | Log in or sign up with Google |
| `/user/`, `/user/me/`, `/user/me/change-password/` | Sign-up and account |
| `/password-reset/`, `/password-reset/confirm/` | Forgotten password |
| `/company-list/`, `/company-list/<alias>/members/` | Companies and their recruiters |
| `/department-list/`, `/location-list/`, `/document-list/` | Company details |
| `/pipeline-list/`, `/stage-list/` | Hiring pipelines |
| `/job-list/` | Jobs; open jobs are public |
| `/file-list/`, `/file-list/<alias>/download/` | Resumes and other private files |
| `/application-list/` and its `history/`, `move/`, `reject/`, `withdraw/` | Applications |
| `/interview-list/`, `/scorecard-list/` | Interviews and evaluations |
| `/notification-list/` and its `read/`, `read-all/`, `unread-count/` | Notifications |
| `/report/overview/`, `/report/job/<alias>/funnel/`, `/report/applications.csv` | Reports |

### Example

Sign up as a recruiter and log in:

```bash
curl -X POST http://localhost:8000/user/ -H "Content-Type: application/json" \
  -d '{"email": "recruiter@example.com", "password": "a-Strong-pass-1", "user_type": "RECRUITER"}'

curl -X POST http://localhost:8000/token/ -H "Content-Type: application/json" \
  -d '{"email": "recruiter@example.com", "password": "a-Strong-pass-1"}'
```

Then, with the `access` token:

1. Recruiter: `POST /company-list/` with `{"company_name": "Acme"}`.
2. Recruiter: `POST /job-list/` with `{"company": "<alias>", "title": "Developer", "description": "...", "status": "open"}`.
   The company gets a default pipeline: Applied, Screening, Interview, Offer, Hired.
3. Candidate: `POST /file-list/` as form data, with `file` (PDF or Word, up to 5 MB) and `file_type=resume`.
4. Candidate: `POST /application-list/` with `{"job": "<alias>", "resume": "<alias>"}`.
5. Recruiter: `POST /application-list/<alias>/move/` with `{"stage": "<alias>"}`.
   Stage aliases are in `GET /pipeline-list/`.

## Google login

1. In the [Google Cloud console](https://console.cloud.google.com/apis/credentials) create an
   OAuth client ID of type "Web application" and add your frontend's address under
   "Authorized JavaScript origins".
2. Put the client ID in `GOOGLE_CLIENT_IDS` in `.env` and list your frontend's
   address in `DJANGO_CORS_ALLOWED_ORIGINS`. No client secret is needed. Then run
   `docker compose up -d --build`.
3. In the frontend, show Google's button and send us the token it returns:

```html
<script src="https://accounts.google.com/gsi/client" async></script>
<div id="g_id_onload" data-client_id="YOUR_CLIENT_ID" data-callback="onGoogle"></div>
<div class="g_id_signin"></div>
<script>
  async function onGoogle({ credential }) {
    const response = await fetch("http://localhost:8000/google-login/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id_token: credential, user_type: "CANDIDATE" }),
    });
    const { access, refresh, created } = await response.json();
  }
</script>
```

`user_type` (`CANDIDATE` or `RECRUITER`) matters only for a new account. If the email already
has a password account, the API answers 400 with a `password` error: ask for that password
and send it as `password` in the same request, once. After that Google alone is enough.

## Scheduled tasks

- Every 10 minutes: remind people of interviews in the next 24 hours
- Hourly: close jobs whose deadline has passed

## Tests

```bash
docker compose exec web python manage.py test
```

## Project structure

| Folder | Contents |
| --- | --- |
| `Applicant_Tracking_System/` | Settings, URLs, Celery |
| `Authentication/` | Users, login, Google login, passwords |
| `common/` | Shared base models, permissions, choices, test helpers |
| `companies/` | Companies, members, departments, locations, documents |
| `workflows/` | Pipelines and stages |
| `jobs/` | Jobs and applications |
| `files/` | Private uploads |
| `interviews/`, `scorecards/` | Interviews and evaluations |
| `notifications/` | In-app and email notifications |
| `reports/` | Reports and CSV export |

## Production notes

- Set `DJANGO_DEBUG=False`, a strong `DJANGO_SECRET_KEY`, and your own
  `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS`.
- `media/` (logos, profile images, company documents) is served by Django only in debug
  mode. Serve it with nginx or similar. Never expose `private_media/`, which holds resumes.
