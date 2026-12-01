"""
Create an HR / Admin login, for example on a new installation without demo data.

    python create_admin.py <user-id>      (asks for the password)
"""
import argparse
import getpass
import sys

from pydantic import ValidationError

from app.core.security import get_password_hash
from app.database.database import SessionLocal, init_db
from app.models import User, UserRole
from app.schemas.auth import UserCreate


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("user_id")
    user_id = parser.parse_args().user_id
    try:
        data = UserCreate(user_id=user_id, role=UserRole.ADMIN, password=getpass.getpass("Password: "))
    except ValidationError as exc:
        for error in exc.errors():
            print(f"{error['loc'][0]}: {error['msg']}")
        return 1
    init_db()
    db = SessionLocal()
    try:
        if db.query(User).filter(User.user_id == data.user_id).first():
            print("User ID already exists.")
            return 1
        db.add(User(
            user_id=data.user_id, password_hash=get_password_hash(data.password), role=UserRole.ADMIN
        ))
        db.commit()
    finally:
        db.close()
    print(f"Admin '{data.user_id}' created. Sign in to the HR / Admin portal.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
