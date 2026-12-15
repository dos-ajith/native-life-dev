from app.core.database import SessionLocal
from app.services.dues_service import DuesService
from app.services.partner_statement_service import PartnerStatementService


def send_dues_statements() -> int:
    with SessionLocal() as db:
        return DuesService(db).send_statements()


def send_partner_statements() -> int:
    with SessionLocal() as db:
        return PartnerStatementService(db).send_all()


def run_statement_jobs() -> None:
    print(f"Sent {send_dues_statements()} COD dues statement(s)")
    print(f"Sent {send_partner_statements()} Delivery Partner statement(s)")


def main() -> None:
    run_statement_jobs()


if __name__ == "__main__":
    main()
