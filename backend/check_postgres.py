"""
PostgreSQL setup helper for PeopleHub HRMS.
Checks the connection configured in backend/.env and suggests fixes.
"""
import sys

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.database.database import normalize_url

SOLUTIONS = """
How to fix it
-------------
1. Docker:      from the project root run  docker compose up -d postgres
2. Local:       install PostgreSQL 15+, create a database called 'peoplehub' and set
                DATABASE_URL in backend/.env to your user and password
3. No server:   delete backend/.env and run  python setup_env.py --sqlite

Then run:  python seed_data.py
"""


def main() -> int:
    url = make_url(normalize_url(settings.DATABASE_URL))
    print("Database:", url.render_as_string(hide_password=True))
    try:
        engine = create_engine(url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        print("FAILED:", getattr(exc, "orig", None) or exc)
        print(SOLUTIONS)
        return 1
    print("SUCCESS: the database is reachable. You can now run: python seed_data.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
