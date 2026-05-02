from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import get_password_hash
from app.models.all_models import ChartAccount, Company, CompanyUser, MailTemplate, User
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
from app.services.counterparty_accounts import backfill_counterparty_accounts
from app.services.journal import backfill_approved_document_entries


REFERENCE_DATA = {
    Role: [("admin", "Admin"), ("operator", "Operator")],
    DocumentType: [
        ("receipt", "Fiş"),
        ("invoice", "Fatura"),
        ("delivery_note", "İrsaliye"),
    ],
    DocumentStatus: [
        ("uploaded", "Yüklendi"),
        ("processing", "İşleniyor"),
        ("needs_review", "İnceleme Bekliyor"),
        ("approved", "Onaylandı"),
        ("rejected", "Reddedildi"),
        ("failed", "Başarısız"),
    ],
    PaymentStatus: [
        ("unpaid", "Ödenmedi"),
        ("partially_paid", "Kısmen Ödendi"),
        ("paid", "Ödendi"),
        ("unknown", "Bilinmiyor"),
    ],
    Currency: [
        ("TRY", "Turkish Lira", "TRY"),
        ("USD", "US Dollar", "$"),
        ("EUR", "Euro", "EUR"),
    ],
    NotificationType: [
        ("processing_failed", "İşleme Hatası"),
        ("needs_review", "İnceleme Gerekiyor"),
        ("approved", "Onaylandı"),
    ],
    CounterpartyType: [
        ("customer", "Müşteri"),
        ("vendor", "Tedarikçi"),
        ("mixed", "Karma"),
    ],
    JobStatus: [
        ("queued", "Kuyrukta"),
        ("processing", "İşleniyor"),
        ("completed", "Tamamlandı"),
        ("failed", "Başarısız"),
    ],
    ReviewStatus: [
        ("open", "Açık"),
        ("resolved", "Çözüldü"),
    ],
    ReviewReasonCode: [
        ("low_confidence", "Düşük güven"),
        ("missing_core_fields", "Temel alanlar eksik"),
        ("vat_total_mismatch", "KDV toplamı uyuşmuyor"),
        ("duplicate_document", "Mükerrer belge"),
    ],
    ReviewActionType: [
        ("approve", "Onayla"),
        ("reject", "Reddet"),
        ("correct_and_approve", "Düzelt ve onayla"),
        ("send_back", "Geri gönder"),
    ],
    MovementDirection: [
        ("debit", "Borç"),
        ("credit", "Alacak"),
    ],
    PaymentMethod: [
        ("cash", "Nakit"),
        ("card", "Kart"),
        ("bank_transfer", "Banka transferi"),
        ("other", "Diğer"),
    ],
    NotificationStatus: [
        ("sent", "Gönderildi"),
        ("failed", "Başarısız"),
    ],
}


CHART_ACCOUNT_DATA = [
    ("100", "Kasa", "Dönen Varlıklar", "Hazır Değerler", "debit"),
    ("102", "Bankalar", "Dönen Varlıklar", "Hazır Değerler", "debit"),
    ("120", "Alıcılar", "Dönen Varlıklar", "Ticari Alacaklar", "debit"),
    ("150", "İlk Madde ve Malzeme", "Dönen Varlıklar", "Stoklar", "debit"),
    ("153", "Ticari Mallar", "Dönen Varlıklar", "Stoklar", "debit"),
    ("191", "İndirilecek KDV", "Dönen Varlıklar", "Diğer Dönen Varlıklar", "debit"),
    ("255", "Demirbaşlar", "Duran Varlıklar", "Maddi Duran Varlıklar", "debit"),
    ("320", "Satıcılar", "Kısa Vadeli Yabancı Kaynaklar", "Ticari Borçlar", "credit"),
    ("360", "Ödenecek Vergi ve Fonlar", "Kısa Vadeli Yabancı Kaynaklar", "Ödenecek Vergi ve Diğer Yükümlülükler", "credit"),
    ("391", "Hesaplanan KDV", "Kısa Vadeli Yabancı Kaynaklar", "Diğer Kısa Vadeli Yabancı Kaynaklar", "credit"),
    ("600", "Yurtiçi Satışlar", "Gelir Tablosu Hesapları", "Brüt Satışlar", "credit"),
    ("602", "Diğer Gelirler", "Gelir Tablosu Hesapları", "Brüt Satışlar", "credit"),
    ("610", "Satıştan İadeler", "Gelir Tablosu Hesapları", "Satış İndirimleri", "debit"),
    ("621", "Satılan Ticari Mallar Maliyeti", "Gelir Tablosu Hesapları", "Satışların Maliyeti", "debit"),
    ("760", "Pazarlama, Satış ve Dağıtım Giderleri", "Maliyet Hesapları", "Pazarlama Satış ve Dağıtım Giderleri", "debit"),
    ("770", "Genel Yönetim Giderleri", "Maliyet Hesapları", "Genel Yönetim Giderleri", "debit"),
    ("780", "Finansman Giderleri", "Maliyet Hesapları", "Finansman Giderleri", "debit"),
]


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

        for code, name, account_class, account_group, normal_balance in CHART_ACCOUNT_DATA:
            account = db.scalar(select(ChartAccount).where(ChartAccount.code == code))
            if account:
                account.name = name
                account.account_class = account_class
                account.account_group = account_group
                account.normal_balance = normal_balance
                account.is_postable = True
                account.is_active = True
                continue
            db.add(
                ChartAccount(
                    code=code,
                    name=name,
                    account_class=account_class,
                    account_group=account_group,
                    normal_balance=normal_balance,
                    is_postable=True,
                    is_active=True,
                )
            )

        template_rows = [
            (
                "needs_review",
                "Belge manuel inceleme bekliyor",
                "<p>Belge manuel inceleme bekliyor.</p>",
                "Belge manuel inceleme bekliyor.",
            ),
            (
                "processing_failed",
                "Belge işleme hatası",
                "<p>Belge işleme hatası oluştu.</p>",
                "Belge işleme hatası oluştu.",
            ),
            (
                "approved",
                "Belge onaylandı",
                "<p>Belge onaylandı.</p>",
                "Belge onaylandı.",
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

        company = db.scalar(select(Company).where(Company.name == "Demo Şirket"))
        if not company:
            company = Company(name="Demo Şirket", tax_id="1234567890", email="info@example.com")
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

        backfill_counterparty_accounts(db)
        backfill_approved_document_entries(db)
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
