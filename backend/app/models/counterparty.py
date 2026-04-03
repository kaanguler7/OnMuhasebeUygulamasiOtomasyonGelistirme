from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.db_types import ID_TYPE
from app.models.mixins import TimestampMixin


class Counterparty(TimestampMixin, Base):
    __tablename__ = "counterparties"
    __table_args__ = (UniqueConstraint("company_id", "tax_id", name="uq_counterparty_company_tax_id"),)

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("companies.id"))
    counterparty_type_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("counterparty_types.id"))
    legal_name: Mapped[str] = mapped_column(String(255), index=True)
    tax_id: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    tax_office: Mapped[str | None] = mapped_column(String(100), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)

    addresses: Mapped[list["CounterpartyAddress"]] = relationship(back_populates="counterparty")
    aliases: Mapped[list["CounterpartyAlias"]] = relationship(back_populates="counterparty")


class CounterpartyAddress(Base):
    __tablename__ = "counterparty_addresses"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    counterparty_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("counterparties.id"))
    address_type: Mapped[str] = mapped_column(String(50))
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    district: Mapped[str | None] = mapped_column(String(100), nullable=True)
    address_text: Mapped[str] = mapped_column(String(500))

    counterparty: Mapped["Counterparty"] = relationship(back_populates="addresses")


class CounterpartyAlias(Base):
    __tablename__ = "counterparty_aliases"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    counterparty_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("counterparties.id"))
    alias_text: Mapped[str] = mapped_column(String(255), index=True)

    counterparty: Mapped["Counterparty"] = relationship(back_populates="aliases")
