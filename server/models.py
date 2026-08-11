from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from server.database import Base
from shared.constants import Role, Section


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(255), default="")
    role: Mapped[str] = mapped_column(String(32), default=Role.DECLARANT.value)
    contacts: Mapped[str] = mapped_column(Text, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    permission_overrides: Mapped[list[UserPermission]] = relationship(back_populates="user")
    view_settings: Mapped[Optional[UserViewSettings]] = relationship(back_populates="user", uselist=False)


class RolePermission(Base):
    __tablename__ = "role_permissions"
    __table_args__ = (UniqueConstraint("role", "section", name="uq_role_section"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    role: Mapped[str] = mapped_column(String(32), index=True)
    section: Mapped[str] = mapped_column(String(64), index=True)
    can_access: Mapped[bool] = mapped_column(Boolean, default=True)
    can_create: Mapped[bool] = mapped_column(Boolean, default=True)
    can_update: Mapped[bool] = mapped_column(Boolean, default=True)
    can_delete: Mapped[bool] = mapped_column(Boolean, default=True)
    visible_columns: Mapped[list] = mapped_column(JSON, default=list)
    visible_fields: Mapped[list] = mapped_column(JSON, default=list)
    required_fields: Mapped[list] = mapped_column(JSON, default=list)


class UserPermission(Base):
    __tablename__ = "user_permissions"
    __table_args__ = (UniqueConstraint("user_id", "section", name="uq_user_section"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    section: Mapped[str] = mapped_column(String(64), index=True)
    can_access: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    can_create: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    can_update: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    can_delete: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    visible_columns: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    visible_fields: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    required_fields: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)

    user: Mapped[User] = relationship(back_populates="permission_overrides")


class UserViewSettings(Base):
    __tablename__ = "user_view_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    show_date_tree: Mapped[bool] = mapped_column(Boolean, default=True)
    hidden_columns: Mapped[dict] = mapped_column(JSON, default=dict)
    my_base_card_view: Mapped[bool] = mapped_column(Boolean, default=False)
    bento_ui: Mapped[bool] = mapped_column(Boolean, default=False)
    bento_ui_ult: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped[User] = relationship(back_populates="view_settings")


class Contract(Base, TimestampMixin):
    __tablename__ = "contracts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    executor: Mapped[str] = mapped_column(String(255), default="")
    customer: Mapped[str] = mapped_column(String(255), default="")
    customer_inn: Mapped[str] = mapped_column(String(32), default="", index=True)
    customer_kpp: Mapped[str] = mapped_column(String(32), default="", index=True)
    executor_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("counterparties.id"), nullable=True, index=True
    )
    customer_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("counterparties.id"), nullable=True, index=True
    )
    contract_number: Mapped[str] = mapped_column(String(128), default="", index=True)
    contract_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    scan_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    scan_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    rate_dt: Mapped[int] = mapped_column(Integer, default=0)
    rate_extra: Mapped[int] = mapped_column(Integer, default=0)
    broker_processing: Mapped[bool] = mapped_column(Boolean, default=False)
    dt_expenses: Mapped[int] = mapped_column(Integer, default=0)


class Counterparty(Base, TimestampMixin):
    __tablename__ = "counterparties"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), default="")
    inn: Mapped[str] = mapped_column(String(32), default="")
    kpp: Mapped[str] = mapped_column(String(32), default="")
    contacts: Mapped[str] = mapped_column(Text, default="")
    note: Mapped[str] = mapped_column(Text, default="")


class Employee(Base, TimestampMixin):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(255), default="")
    position: Mapped[str] = mapped_column(String(128), default="")
    contacts: Mapped[str] = mapped_column(Text, default="")
    note: Mapped[str] = mapped_column(Text, default="")


class Service(Base, TimestampMixin):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), default="")
    price: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    note: Mapped[str] = mapped_column(Text, default="")


class DeclarantCostRecord(Base, TimestampMixin):
    __tablename__ = "declarant_cost_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    dt_number: Mapped[str] = mapped_column(String(128), default="", index=True)
    dt_issue_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    customer: Mapped[str] = mapped_column(String(255), default="")
    customer_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("counterparties.id"), nullable=True, index=True
    )
    goods_count: Mapped[int] = mapped_column(Integer, default=0)
    customs_control: Mapped[str] = mapped_column(String(255), default="")
    client_manager: Mapped[str] = mapped_column(String(255), default="")
    declarant_name: Mapped[str] = mapped_column(String(255), default="")
    declarant_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id"), nullable=True, index=True
    )
    note: Mapped[str] = mapped_column(Text, default="")

    author: Mapped[User] = relationship(foreign_keys=[author_id])
    accountant_record: Mapped[Optional[AccountantCostRecord]] = relationship(
        back_populates="declarant_record", uselist=False
    )


class AccountantCostRecord(Base, TimestampMixin):
    __tablename__ = "accountant_cost_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    declarant_record_id: Mapped[int] = mapped_column(
        ForeignKey("declarant_cost_records.id", ondelete="CASCADE"), unique=True
    )
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    contract_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("contracts.id"), nullable=True, index=True
    )
    customer_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("counterparties.id"), nullable=True, index=True
    )
    contract_number: Mapped[str] = mapped_column(String(128), default="")
    contract_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    invoice_number: Mapped[str] = mapped_column(String(128), default="")
    act_number: Mapped[str] = mapped_column(String(128), default="")
    main_sheet_price: Mapped[int] = mapped_column(Integer, default=0)
    extra_goods_qty: Mapped[int] = mapped_column(Integer, default=0)
    extra_goods_price: Mapped[int] = mapped_column(Integer, default=0)
    total_rub: Mapped[int] = mapped_column(Integer, default=0)
    payment_status: Mapped[str] = mapped_column(String(32), default="Не оплачен")
    note: Mapped[str] = mapped_column(Text, default="")
    tax_dt: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"))
    bkt_paid: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"))
    bkt_unpaid: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"))

    author: Mapped[User] = relationship()
    declarant_record: Mapped[DeclarantCostRecord] = relationship(back_populates="accountant_record")
    rebill_lines: Mapped[list[RebillLine]] = relationship(
        back_populates="accountant_record", cascade="all, delete-orphan"
    )


class RebillLine(Base):
    __tablename__ = "rebill_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    accountant_record_id: Mapped[int] = mapped_column(
        ForeignKey("accountant_cost_records.id", ondelete="CASCADE"), index=True
    )
    service_name: Mapped[str] = mapped_column(String(255), default="")
    incoming_invoice: Mapped[str] = mapped_column(String(255), default="")
    incoming_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"))
    outgoing_invoice: Mapped[str] = mapped_column(String(255), default="")
    outgoing_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"))
    payment_status: Mapped[str] = mapped_column(String(32), default="Не оплачен")
    note: Mapped[str] = mapped_column(Text, default="")
    tax_service: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"))

    accountant_record: Mapped[AccountantCostRecord] = relationship(back_populates="rebill_lines")


# resolve forward refs for type checkers
Section  # noqa: B018
Role  # noqa: B018