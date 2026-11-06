# Novincolor

Django (REST API) backend + Nuxt (Vue, SSR) frontend in one repository.

```
novincolor/
├─ backend/    Django 6 + DRF
└─ frontend/   Nuxt 4 (SSR)
```

## How to run the project

### Requirements

- Python 3.12+
- Node.js (LTS)
- Git

### 1. Clone

```bash
git clone https://github.com/Mahdieshn/novincolor.git
cd novincolor
```

### 2. Backend setup (first time only)

```bash
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env
```

Edit `backend/.env` for local development:

```
SECRET_KEY=any-long-random-string
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:3000
CSRF_TRUSTED_ORIGINS=http://localhost:3000
```

Without `DATABASE_URL` the backend uses SQLite (`db.sqlite3`). To use PostgreSQL set
`DATABASE_URL=postgres://user:password@localhost:5432/novincolor`.

Generate a secret key if needed:

```bash
.venv\Scripts\python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

Create the database tables and an admin user:

```bash
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py createsuperuser
```

### 3. Frontend setup (first time only)

```bash
cd frontend
npm install
```

### 4. Run (every time)

Open two terminals.

Backend (port 8000):

```bash
cd backend
.venv\Scripts\python manage.py runserver
```

Frontend (port 3000):

```bash
cd frontend
npm run dev
```

### 5. Open

| What | URL |
| --- | --- |
| Site | http://localhost:3000 |
| API health check | http://localhost:3000/api/health/ |
| Django admin | http://localhost:3000/admin/ |

Always use port `3000` in the browser. In development Nuxt proxies `/api`, `/admin`
and `/static` to Django on port `8000` (see `frontend/nuxt.config.ts`), the same way
Nginx will do on the server. Opening `localhost:8000` directly shows a 404 page for
`/`, which is expected: only `/api/` and `/admin/` exist there.

## Useful commands

```bash
# backend (from backend/)
.venv\Scripts\python manage.py makemigrations
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py startapp <name>
.venv\Scripts\pip freeze > requirements.txt   # after installing a new package

# frontend (from frontend/)
npm run build                                  # production build
node .output/server/index.mjs                  # run the production build locally
```

## Notes

- `backend/.env` is not in Git (it holds the secret key). Create it from `.env.example` on every machine.
- Do not open ports 3000 or 8000 on the production server. Only Nginx (80/443) is public.
