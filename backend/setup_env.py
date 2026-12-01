"""
Create backend/.env for PeopleHub HRMS from .env.example, with a random SECRET_KEY.

    python setup_env.py            # PostgreSQL (edit DATABASE_URL afterwards)
    python setup_env.py --sqlite   # no database server needed
"""
import argparse
import secrets
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def create_env_file(sqlite: bool = False) -> bool:
    """Write .env unless it exists. Returns True when a file was created."""
    env_path = HERE / ".env"
    if env_path.exists():
        print(f"{env_path} already exists - left unchanged.")
        return False
    lines = []
    for line in (HERE / ".env.example").read_text(encoding="utf-8").splitlines():
        if line.startswith("SECRET_KEY="):
            line = f"SECRET_KEY={secrets.token_urlsafe(48)}"
        elif line.startswith("DATABASE_URL=") and sqlite:
            line = f"DATABASE_URL=sqlite:///{(HERE / 'peoplehub.db').as_posix()}"
        lines.append(line)
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f".env file created at: {env_path}")
    if not sqlite:
        print("Update DATABASE_URL with your PostgreSQL password.")
    print("OPENAI_API_KEY is optional. Next: python seed_data.py")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sqlite", action="store_true", help="use a local SQLite file")
    create_env_file(parser.parse_args().sqlite)
    sys.exit(0)
