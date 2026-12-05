# Novincolor

Online store for car paint and polish products. Replaces an existing WordPress/WooCommerce shop.

| Folder | What | Tech |
| --- | --- | --- |
| `backend/` | JSON API, database, admin | Django 6, Django REST Framework, PostgreSQL |
| `frontend/` | Storefront (server-side rendered) | Nuxt 4, Vue 3, TypeScript |
| `docs/` | API contract and guides | Markdown, OpenAPI |
| `PLAN.md` | Roadmap, in Persian | |

## Documentation map

| If you are... | Read |
| --- | --- |
| Building the **frontend** | [docs/FRONTEND_GUIDE.md](docs/FRONTEND_GUIDE.md) (start here), then [docs/API_DRAFTS.md](docs/API_DRAFTS.md) for open API decisions |
| Looking for the **exact API schema** | [docs/openapi.yaml](docs/openapi.yaml), or Swagger UI at http://localhost:3000/api/docs/ while the backend runs |
| Wondering **what changed in the API** | [docs/API_CHANGELOG.md](docs/API_CHANGELOG.md) |
| Working on the **backend** or the roadmap | [PLAN.md](PLAN.md) |

## Run the project locally

### Requirements

- Python 3.12+
- Node.js (LTS)
- PostgreSQL 16+ (or skip it and use SQLite for a quick start, see below)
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

On macOS/Linux use `.venv/bin/pip`, `.venv/bin/python` and `cp` instead.

Replace the example `SECRET_KEY` in `backend/.env` with a generated key. Django reads `backend/.env` for this environment. Git tracks `backend/.env.example`, which provides local defaults and lists optional settings in comments. Keep real credentials in `backend/.env` or in the server's environment.

The local defaults use SQLite, print login codes in the Django terminal, and enable the simulated payment gateway. CORS can stay empty because Nuxt proxies Django on the storefront's origin.

Database options:

- **PostgreSQL (what production uses).** Create a role and database, then set `DATABASE_URL`. The role needs `CREATEDB` so the tests can create their own test database: `ALTER USER novincolor CREATEDB;`
- **SQLite (quickest).** Leave `DATABASE_URL` out and the backend uses `backend/db.sqlite3`.

Generate a secret key:

```bash
.venv\Scripts\python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

Create the tables, then load data (pick one):

```bash
.venv\Scripts\python manage.py migrate

# A) Fake demo data: 12 products with placeholder images. Best for frontend work.
.venv\Scripts\python manage.py seed_demo

# B) The real catalog from a WooCommerce CSV export (ask the project owner for the file)
.venv\Scripts\python manage.py import_woocommerce path\to\export.csv --dry-run   # check first
.venv\Scripts\python manage.py import_woocommerce path\to\export.csv
.venv\Scripts\python manage.py import_woocommerce path\to\export.csv --images    # download images (~70 MB)
```

`ADMIN_GATE_ENABLED=False` turns off the production two-step gate in front of `/admin/` (customers get 404 and staff must pass an OTP login plus a password), so locally you can use Django's normal admin login. Leave it `True` on the server.

Optionally create an admin user for `/admin/` (you can also just sign in with a phone number on the site):

```bash
.venv\Scripts\python manage.py createsuperuser
```

### Resetting the database (like `migrate:fresh --seed`)

```bash
.venv\Scripts\python manage.py fresh                       # drop all tables, migrate, load demo data (asks to confirm)
.venv\Scripts\python manage.py fresh --yes --admin 09120000000   # no prompt, plus a dev superuser (password: admin)
.venv\Scripts\python manage.py fresh --import path\to\export.csv # real catalog instead of demo data
.venv\Scripts\python manage.py fresh --no-seed             # empty schema only
```

Only runs with `DEBUG=True`. It wipes the database in `DATABASE_URL`, including imported real products, so use SQLite or a separate dev database if you want to keep them.

### 3. Frontend setup (first time only)

```bash
cd frontend
npm install
```

### 4. Run (every time)

Two terminals.

```bash
# Terminal 1: backend, port 8000
cd backend
.venv\Scripts\python manage.py runserver

# Terminal 2: frontend, port 3000
cd frontend
npm run dev
```

### 5. Open

| What | URL |
| --- | --- |
| Site | http://localhost:3000 |
| API docs (Swagger UI) | http://localhost:3000/api/docs/ |
| API health check | http://localhost:3000/api/health/ |
| Django admin | http://localhost:3000/admin/ |

Always use `http://localhost:3000` (not `127.0.0.1`, not port 8000). In development Nuxt proxies `/api`, `/admin`, `/static` and `/media` to Django on port 8000; in production Nginx does the same. Opening port 8000 directly shows a 404 page at `/`, which is expected.

### Logging in during development

Login is by phone number plus a one-time code. In development no SMS is sent: the code is printed in the **terminal that runs `runserver`**:

```
OTP for 09123456789: 123456
```

Type any valid Iranian mobile number (`09xxxxxxxxx`); the account is created on first login.

## Production environment

- See [CI/CD setup](deploy/README.md) for GitHub Actions checks and deployment to the existing server.
- Set a unique `SECRET_KEY` and a PostgreSQL `DATABASE_URL`. Set `DEBUG=False` and `ADMIN_GATE_ENABLED=True`.
- Set `ALLOWED_HOSTS` to the shop's domain and `CSRF_TRUSTED_ORIGINS` to its HTTPS origin. Leave `CORS_ALLOWED_ORIGINS` empty when Nginx serves the storefront and API on the same origin. Set `USE_X_FORWARDED_FOR=True` only behind a trusted Nginx proxy that sets `X-Forwarded-For`.
- Set `OTP_DEFAULT_CHANNEL=sms` and configure the sms.ir credentials below. Set `SITE_URL` to the public shop URL to include an order link in the paid SMS.
- Set `PUBLIC_BASE_URL` to the public HTTPS address for bank callbacks. Set `PAYMENT_GATEWAYS=saderat,kish` in `backend/.env` to offer both banks and fill in their credentials. Nuxt reads the active list from Django.

## Server jobs and staff accounts

- Unpaid orders are cancelled (and stock returned) by `manage.py expire_orders --minutes 60`. On the server run it every 10 minutes with the systemd units in `deploy/systemd/` (copy both to `/etc/systemd/system/`, then `systemctl enable --now novincolor-expire-orders.timer`).
- Staff need a usable password to pass the admin gate. On the server create the first one with `python manage.py createsuperuser` (a staff user without a password cannot enter `/admin/`). A forgotten password: `python manage.py changepassword <phone>`.
- Money that arrived for an order that was cancelled meanwhile (or paid twice) is flagged: in the admin open Payments and filter "نیاز به بازگشت وجه"; refund it by hand at the bank. Check it daily.

## SMS

Login codes use an sms.ir template (`SMSIR_API_KEY`, `SMSIR_OTP_TEMPLATE_ID`, `SMSIR_OTP_PARAMETER`). Order messages (paid, processing, shipped) are plain texts sent from our service line (`SMSIR_LINE_NUMBER`); the texts are `SMS_ORDER_TEXTS` in `config/settings.py`. Without the key and line number no SMS is sent. In the admin, save the order's tracking code before running the "shipped" action so it is included in the message.

## Payment gateways

Codes are listed in `PAYMENT_GATEWAYS` (comma separated). With `DEBUG=True`, `dev` runs the local fake bank through the normal payment callback. `saderat` needs `SADERAT_TERMINAL_ID` (8 digits from the bank) and `PUBLIC_BASE_URL` (the public site address, used to build the callback URL). `kish` (IranKish) needs `KISH_TERMINAL_ID`, `KISH_PASSWORD`, `KISH_ACCEPTOR_ID` and `KISH_PUBLIC_KEY` (the bank's RSA public key, PEM; in `.env` write it on one line with `\n` between lines). Adding a bank means one file in `backend/orders/payments/`.

Run `python manage.py migrate` on deployment to add the round-robin state. At payment, customers can choose a bank or use the default automatic option. Django assigns each order's first automatic payment in the order listed in `PAYMENT_GATEWAYS`. Automatic retries keep the assigned bank while it stays active. Keep the credentials for a bank available until its in-flight payments have settled.

For a private simulation on the production shop, use `PAYMENT_GATEWAYS=saderat,kish,dev` and `PAYMENT_DEV_USER_ID=<Django user ID>` in `backend/.env`, with `DEBUG=False`. Find the numeric ID in the user's Django admin edit URL. The signed-in account can manually choose the simulator on its own pending orders. Simulating success or failure leaves the order and payment records unchanged. Remove `dev` or clear the user ID by setting it to `0` to disable the simulator.

## Tests

```bash
cd backend
.venv\Scripts\python manage.py test
```

Runs against the database in `DATABASE_URL` (a throwaway `test_<name>` database on PostgreSQL). To run on SQLite in memory instead:

```bash
set DATABASE_URL=sqlite:///:memory:
.venv\Scripts\python manage.py test
```

## Useful commands

```bash
# backend (from backend/)
.venv\Scripts\python manage.py makemigrations
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py sync_category_icons  # cache selected category icons (safe to repeat)
.venv\Scripts\python manage.py seed_demo --clear     # remove the demo data again
.venv\Scripts\python manage.py spectacular --file ../docs/openapi.yaml --validate   # regenerate the API schema
.venv\Scripts\pip freeze > requirements.txt          # after installing a package

# frontend (from frontend/)
npm run build                                        # production build
node .output/server/index.mjs                        # run the production build locally
```

Regenerate `docs/openapi.yaml` and add an entry to `docs/API_CHANGELOG.md` whenever an API response changes.

## Notes

- Git ignores `backend/.env` and `backend/media/`.
- Money is always an integer number of **toman**.
- Do not open ports 3000 or 8000 on the production server. Only Nginx (80/443) is public.
