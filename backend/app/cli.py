import argparse
from getpass import getpass
import sys

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.services.admin_auth_service import create_admin_account, validate_admin_email


def _prompt_email() -> str:
    while True:
        try:
            return validate_admin_email(input("Admin email: "))
        except ValueError as error:
            print(error, file=sys.stderr)


def _prompt_password() -> str:
    while True:
        password = getpass("Admin password (12-128 characters): ")
        confirmation = getpass("Confirm admin password: ")
        if password != confirmation:
            print("Passwords do not match.", file=sys.stderr)
            continue
        if not 12 <= len(password) <= 128:
            print("Password must contain between 12 and 128 characters.", file=sys.stderr)
            continue
        return password


def create_initial_admin(db: Session, email: str | None = None) -> str:
    normalized_email = validate_admin_email(email) if email else _prompt_email()
    password = _prompt_password()
    account = create_admin_account(db, normalized_email, password)
    return account.email


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Manage the initial portfolio admin account.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    create_parser = subparsers.add_parser(
        "create-admin",
        help="Create the initial admin account using an interactive password prompt.",
    )
    create_parser.add_argument("--email", help="Admin email address; prompted if omitted.")
    args = parser.parse_args(argv)

    db = SessionLocal()
    try:
        email = create_initial_admin(db, args.email)
    except ValueError as error:
        db.rollback()
        print(f"Admin account was not created: {error}", file=sys.stderr)
        return 1
    finally:
        db.close()

    print(f"Created initial admin account for {email}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
