# Finance Data Processing and Access Control Backend

A fully featured Django REST Framework backend for a finance dashboard system with role-based access control, financial records management, and analytics APIs.

---

## Tech Stack

| Tool | Purpose |
|------|---------|
| Django 4.2 | Core web framework |
| Django REST Framework | REST API layer |
| SimpleJWT | JWT-based authentication |
| drf-spectacular | Swagger / OpenAPI documentation |
| django-filter | Advanced query filtering |
| SQLite | Database (zero-config, built-in) |

---

## Quick Start

### 1. Clone / Extract the project

```bash
cd finance_backend
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Activate it:
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run migrations

```bash
python manage.py migrate
```

### 5. Seed sample data

```bash
python manage.py seed_data
```

This creates 3 users and ~100 financial records across the last 6 months.

### 6. Start the server

```bash
python manage.py runserver
```

### 7. Open Swagger UI

Visit: **http://127.0.0.1:8000/api/docs/**

---

## Seeded Login Credentials

| Username | Password | Role |
|----------|----------|------|
| `admin_user` | `Admin@123` | Admin |
| `analyst_user` | `Analyst@123` | Analyst |
| `viewer_user` | `Viewer@123` | Viewer |

---

## Roles & Permissions

| Endpoint | Viewer | Analyst | Admin |
|----------|--------|---------|-------|
| Login / Profile | ✅ | ✅ | ✅ |
| View Records | ✅ | ✅ | ✅ |
| Create / Update Records | ❌ | ✅ | ✅ |
| Delete Records | ❌ | ❌ | ✅ |
| Dashboard / Analytics | ❌ | ✅ | ✅ |
| Manage Users | ❌ | ❌ | ✅ |

---

## API Endpoints

### Auth — `/api/auth/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/login/` | Login, returns JWT tokens |
| POST | `/api/auth/refresh/` | Refresh access token |
| POST | `/api/auth/logout/` | Logout (blacklists token) |
| GET | `/api/auth/me/` | Get own profile |
| PATCH | `/api/auth/me/` | Update own profile |

### Users — `/api/users/` (Admin only)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/users/` | List all users |
| POST | `/api/users/` | Create a new user |
| GET | `/api/users/{id}/` | Get user by ID |
| PATCH | `/api/users/{id}/` | Update user |
| DELETE | `/api/users/{id}/` | Delete user |
| PATCH | `/api/users/{id}/role/` | Change user role |
| PATCH | `/api/users/{id}/status/` | Activate/deactivate user |

### Records — `/api/records/`

| Method | Endpoint | Access | Description |
|--------|----------|--------|-------------|
| GET | `/api/records/` | All | List records (with filters) |
| POST | `/api/records/` | Analyst, Admin | Create record |
| GET | `/api/records/{id}/` | All | Get record by ID |
| PUT | `/api/records/{id}/` | Analyst, Admin | Full update |
| PATCH | `/api/records/{id}/` | Analyst, Admin | Partial update |
| DELETE | `/api/records/{id}/` | Admin | Soft delete |

**Query Filters:**
- `type` — `income` or `expense`
- `category` — `salary`, `rent`, `food`, `transport`, etc.
- `date_from` / `date_to` — date range (YYYY-MM-DD)
- `amount_min` / `amount_max` — amount range
- `search` — search within notes
- `ordering` — `date`, `-date`, `amount`, `-amount`
- `page` / `page_size` — pagination

### Dashboard — `/api/dashboard/` (Analyst, Admin)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/dashboard/summary/` | Overall totals and balance |
| GET | `/api/dashboard/categories/` | Breakdown by category |
| GET | `/api/dashboard/trends/monthly/` | Monthly income/expense trends |
| GET | `/api/dashboard/trends/weekly/` | Weekly income/expense trends |
| GET | `/api/dashboard/recent/` | Recent transactions |
| GET | `/api/dashboard/top-categories/` | Top spending/earning categories |
| GET | `/api/dashboard/range/` | Summary for custom date range |

### Swagger / Docs

| URL | Description |
|-----|-------------|
| `/api/docs/` | Swagger UI (interactive) |
| `/api/redoc/` | ReDoc UI (read-only) |
| `/api/schema/` | Raw OpenAPI JSON schema |

---

## How to Use Swagger UI

1. Go to `http://127.0.0.1:8000/api/docs/`
2. Use `POST /api/auth/login/` with credentials (e.g. `admin_user` / `Admin@123`)
3. Copy the `access` token from the response
4. Click the **Authorize** button (top right 🔒)
5. Enter: `Bearer <your_access_token>`
6. Click **Authorize** — now all endpoints are authenticated
7. Explore and test all endpoints!

---

## Project Structure

```
finance_backend/
├── manage.py
├── requirements.txt
├── README.md
├── db.sqlite3                   # Created after migrate
│
├── finance_backend/             # Project config
│   ├── settings.py
│   └── urls.py
│
├── users/                       # User management + auth
│   ├── models.py                # Custom User model with roles
│   ├── serializers.py
│   ├── views.py                 # Auth views (login, logout, profile)
│   ├── user_views.py            # Admin user management views
│   ├── permissions.py           # Role-based permission classes
│   ├── urls.py                  # Auth routes
│   ├── user_urls.py             # User management routes
│   └── management/commands/
│       └── seed_data.py         # Data seeder
│
├── records/                     # Financial records
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── filters.py               # Date/amount/category filters
│   └── urls.py
│
└── dashboard/                   # Analytics APIs
    ├── views.py                 # Summary, trends, categories
    └── urls.py
```

---

## Assumptions & Design Decisions

- **SQLite** is used for simplicity — no DB server setup required. Can be swapped to PostgreSQL by changing `DATABASES` in `settings.py`.
- **Soft delete** is implemented — deleted records set `is_deleted=True` and are hidden from all APIs but not permanently removed from the database.
- **Users cannot change their own role** — only an Admin can reassign roles.
- **Admins cannot deactivate their own account** — prevents lockout.
- **Date validation** — financial record dates cannot be in the future.
- **Amount validation** — amounts must be greater than zero.
- **JWT tokens** — access tokens expire in 24 hours; refresh tokens in 7 days.
- **Pagination** — all list endpoints return paginated results (default 10 per page, max 100).

---

## Optional: Django Admin Panel

```bash
python manage.py createsuperuser
```

Then visit: `http://127.0.0.1:8000/admin/`
