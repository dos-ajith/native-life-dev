from app.core.database import SessionLocal
from app.services.dues_service import DuesService


def send_dues_statements() -> int:
    with SessionLocal() as db:
        return DuesService(db).send_statements()


def main() -> None:
    print(f"Sent {send_dues_statements()} COD dues statement(s)")


if __name__ == "__main__":
    main()
