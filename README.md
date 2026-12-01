# PeopleHub HRMS

A centralized Human Resource Management System: FastAPI backend, Streamlit frontend, PostgreSQL,
ChromaDB for semantic CV search.

## Modules

| Module | Employee | HR / Admin |
|---|---|---|
| Home, login, registration | Register with employee ID + work email | Approve, block, create and reset sign-ins |
| Employee management | View profile, edit contact details | Add, edit, deactivate employees; departments |
| Attendance | Check in / out, calendar, trend, export | Any day's records, corrections, missing check-outs |
| Leave | Balances, apply, cancel, history | Approve, reject with a reason, reopen, leave policy |
| Payroll | Salary structure, PDF payslips, tax statement | Salary structures, monthly runs, mark paid, payslips, CSV |
| CV / skills | Skills, tools, experience, certifications, CV export | Project staffing with match scores and search by description |
| Announcements | Read by category | Publish, delete |
| Holidays | Calendar and upcoming list | Add, edit, delete, yearly holidays |
| Reports & analytics | – | Overview dashboard, saved reports with CSV export |
| AI assistant | Own data, apply for leave after confirmation | Pending leave, employee search, navigation |

HR staff can also sign in to the employee portal for their own attendance, leave and payslips.

## Quick start

### Docker (recommended)

```bash
cp .env.example .env
# put a random value in SECRET_KEY:
python -c "import secrets; print(secrets.token_urlsafe(48))"
docker compose up --build
```

- App: http://localhost:8501
- API and interactive docs: http://localhost:8000/docs

### Windows, without Docker

Double-click `run_app.bat`. The first start creates `.venv`, a `backend/.env` with a random secret key, and a
SQLite database with demo data, then starts the API and the app.

If Windows reports *"An Application Control policy has blocked this file"* (Smart App Control), Python packages
with native code cannot load on that computer; use Docker.

### Manual setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate
pip install -r backend/requirements-dev.txt -r frontend/requirements.txt
pip install -r backend/requirements-search.txt   # optional: search by description

cd backend
python setup_env.py            # or: python setup_env.py --sqlite
python check_postgres.py       # optional: test the database connection
python seed_data.py            # creates the tables and demo data
uvicorn app.main:app --reload  # terminal 1

cd ..\frontend
streamlit run app.py           # terminal 2
```

Set `API_BASE_URL` for the frontend if the API is not at `http://localhost:8000`.

## Demo accounts

Created by `seed_data.py`. These passwords are public: never seed a database with real data, and set
`SEED_DEMO_DATA=false` in `.env` for real use.

| Portal | User ID | Password |
|---|---|---|
| HR / Admin | `admin` | `admin123` |
| HR / Admin | `Pabitra` | `Pabi` |
| HR / Admin | `Arunanshu` | `Arun` |
| Employee | `PH-2048` | `PeopleHub` |
| Employee | `john.doe`, `jane.smith`, `bob.johnson`, `alice.williams`, `charlie.brown` | `password123` |

Starting without demo data? Create the first admin from `backend/`:

```bash
python create_admin.py <user-id>
```

## Configuration

`backend/.env` (or the environment). With Docker, use `.env` in the project root.

| Variable | Meaning |
|---|---|
| `DATABASE_URL` | `postgresql://user:password@host:5432/db` or `sqlite:///peoplehub.db` |
| `SECRET_KEY` | Signs login tokens. Required, at least 32 random characters |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Session length, default 120 |
| `CHROMA_DIR` | Folder of the CV search index, default `backend/chroma_data` |
| `LATE_AFTER` | A check-in at or after this time is late, default `09:00` |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | Optional. With a key, chat messages and the HR data needed to answer them are sent to OpenAI. Without one the assistant uses built-in rules |
| `APP_TIMEZONE` | Docker only, default `Asia/Kolkata`. Attendance uses the server's local time |

## Search by description (ChromaDB)

On the HR **Projects** page, HR can describe who they need ("someone who can design mobile app screens") and CVs
are compared by meaning instead of exact keywords.

- PostgreSQL stays the main database. ChromaDB is a search index over roles, summaries, skills, tools, experience,
  certifications and projects. It is brought up to date before every search and can be deleted at any time.
- Names, contact details and salaries are not indexed. The embedding model (all-MiniLM-L6-v2) runs locally: CV text
  is not sent to any outside service.
- The similarity is a ranking aid, not a judgement of a person. Results below 25% are hidden; check the CV entries
  shown as the reason.
- Docker includes it. Elsewhere: `pip install -r backend/requirements-search.txt` (the first search downloads the
  79 MB model). Without it, only this search is unavailable.
- It adds about 750 MB to the backend image and 200 MB of memory once used. Run one server process per index folder
  (`CHROMA_DIR`).

## Database migrations

The server and the seed script bring the schema up to date on start. Databases created by earlier versions of
this project are upgraded in place (back them up first). By hand, from `backend/`:

```bash
alembic upgrade head
alembic revision --autogenerate -m "description"
alembic downgrade -1
```

## Tests

```bash
cd backend
pytest
pytest --cov=app
```

Tests use a temporary SQLite file. To run them on PostgreSQL set `TEST_DATABASE_URL` to an **empty** database:
everything in it is deleted.

## Project structure

```
backend/
  app/main.py         application entry point
  app/core/           settings, security, access-control dependencies
  app/database/       engine, session, migrations on start
  app/models/         SQLAlchemy models
  app/schemas/        Pydantic schemas
  app/routers/        API endpoints, one file per module
  app/services/       attendance, leave, payroll, matching rules and CV search
  app/ai/             assistant: intents, permissions, read-only tools
  alembic/            migrations
  tests/              pytest suite
  seed_data.py  create_admin.py  setup_env.py  check_postgres.py
frontend/
  app.py              page routing
  services/           API client, sign-in
  utils/store.py      HR portal data access
  utils/me.py         employee portal data access
  utils/*layout.py    page shells
  components/         AI assistant
  views/              home/sign-in, employee/ and admin/ pages
docker-compose.yml
```

## Security

- Passwords hashed with bcrypt; login attempts throttled
- JWT sessions; role and active flag are checked in the database on every request, so deactivating someone
  signs them out immediately
- Self-registration only for employees HR has added, always as employee, always pending HR approval
- Employees can only reach their own records; HR endpoints require the admin role
- The server refuses to start with a missing or default `SECRET_KEY`
- The assistant cannot change data; leave requests it prepares are sent only after the user confirms

Put both services behind HTTPS before using them outside your own computer.

## License

MIT
