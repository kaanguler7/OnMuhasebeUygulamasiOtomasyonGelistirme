from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import get_password_hash
from app.models.all_models import Company, CompanyUser, MailTemplate, User
from app.models.reference import (
    CounterpartyType,
    Currency,
    DocumentStatus,
    DocumentType,
    JobStatus,
    MovementDirection,
    NotificationStatus,
    NotificationType,
    PaymentMethod,
    PaymentStatus,
    ReviewActionType,
    ReviewReasonCode,
    ReviewStatus,
    Role,
)


REFERENCE_DATA = {
    Role: [("admin", "Admin"), ("operator", "Operator")],
    DocumentType: [
        ("receipt", "Fis"),
        ("invoice", "Fatura"),
        ("delivery_note", "Irsaliye"),
    ],
    DocumentStatus: [
        ("uploaded", "Yuklendi"),
        ("processing", "Isleniyor"),
        ("needs_review", "Inceleme Bekliyor"),
        ("approved", "Onaylandi"),
        ("rejected", "Reddedildi"),
        ("failed", "Basarisiz"),
    ],
    PaymentStatus: [
        ("unpaid", "Odenmedi"),
        ("partially_paid", "Kismen Odendi"),
        ("paid", "Odendi"),
        ("unknown", "Bilinmiyor"),
    ],
    Currency: [
        ("TRY", "Turkish Lira", "TRY"),
        ("USD", "US Dollar", "$"),
        ("EUR", "Euro", "EUR"),
    ],
    NotificationType: [
        ("processing_failed", "Isleme Hatasi"),
        ("needs_review", "Inceleme Gerekiyor"),
        ("approved", "Onaylandi"),
    ],
    CounterpartyType: [
        ("customer", "Musteri"),
        ("vendor", "Tedarikci"),
        ("mixed", "Karma"),
    ],
    JobStatus: [
        ("queued", "Queued"),
        ("processing", "Processing"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ],
    ReviewStatus: [
        ("open", "Open"),
        ("resolved", "Resolved"),
    ],
    ReviewReasonCode: [
        ("low_confidence", "Low confidence"),
        ("missing_core_fields", "Missing core fields"),
        ("vat_total_mismatch", "VAT total mismatch"),
        ("duplicate_document", "Duplicate document"),
    ],
    ReviewActionType: [
        ("approve", "Approve"),
        ("reject", "Reject"),
        ("correct_and_approve", "Correct and approve"),
        ("send_back", "Send back"),
    ],
    MovementDirection: [
        ("debit", "Debit"),
        ("credit", "Credit"),
    ],
    PaymentMethod: [
        ("cash", "Cash"),
        ("card", "Card"),
        ("bank_transfer", "Bank transfer"),
        ("other", "Other"),
    ],
    NotificationStatus: [
        ("sent", "Sent"),
        ("failed", "Failed"),
    ],
}


def create_schema() -> None:
    Base.metadata.create_all(bind=engine)


def seed_data() -> None:
    settings = get_settings()
    with SessionLocal() as db:
        for model, entries in REFERENCE_DATA.items():
            for entry in entries:
                code = entry[0]
                exists = db.scalar(select(model).where(model.code == code))
                if exists:
                    continue
                if len(entry) == 2:
                    db.add(model(code=entry[0], name=entry[1]))
                else:
                    db.add(model(code=entry[0], name=entry[1], symbol=entry[2]))

        template_rows = [
            (
                "needs_review",
                "Belge manuel inceleme bekliyor",
                "<p>Belge manuel inceleme bekliyor.</p>",
                "Belge manuel inceleme bekliyor.",
            ),
            (
                "processing_failed",
                "Belge isleme hatasi",
                "<p>Belge isleme hatasi olustu.</p>",
                "Belge isleme hatasi olustu.",
            ),
            (
                "approved",
                "Belge onaylandi",
                "<p>Belge onaylandi.</p>",
                "Belge onaylandi.",
            ),
        ]
        for code, subject_template, html_template, text_template in template_rows:
            if db.scalar(select(MailTemplate).where(MailTemplate.code == code)):
                continue
            db.add(
                MailTemplate(
                    code=code,
                    subject_template=subject_template,
                    html_template=html_template,
                    text_template=text_template,
                    is_active=True,
                )
            )

        admin = db.scalar(select(User).where(User.email == settings.demo_admin_email))
        if not admin:
            admin = User(
                full_name="Demo Admin",
                email=settings.demo_admin_email,
                password_hash=get_password_hash(settings.demo_admin_password),
                is_active=True,
            )
            db.add(admin)
            db.flush()

        company = db.scalar(select(Company).where(Company.name == "Demo Sirket"))
        if not company:
            company = Company(name="Demo Sirket", tax_id="1234567890", email="info@example.com")
            db.add(company)
            db.flush()

        admin_role = db.scalar(select(Role).where(Role.code == "admin"))
        membership = None
        if admin and company:
            membership = db.scalar(
                select(CompanyUser).where(
                    CompanyUser.company_id == company.id,
                    CompanyUser.user_id == admin.id,
                )
            )
        if admin_role and admin and company and not membership:
            db.add(
                CompanyUser(
                    company_id=company.id,
                    user_id=admin.id,
                    role_id=admin_role.id,
                    is_active=True,
                )
            )

        db.commit()


def init_db(create_tables: bool = True) -> None:
    if create_tables:
        create_schema()
    seed_data()


def seed_existing_schema() -> None:
    try:
        seed_data()
    except OperationalError as exc:
        raise RuntimeError(
            "Database schema is missing. Run 'alembic upgrade head' first "
            "or enable ONMUHASEBE_BOOTSTRAP_SCHEMA=true for local bootstrap."
        ) from exc


if __name__ == "__main__":
    init_db()

