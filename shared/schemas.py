from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from shared.constants import Role, Section


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Auth / Users ---


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserBase(BaseModel):
    username: str
    full_name: str
    role: Role
    contacts: str = ""
    is_active: bool = True


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[Role] = None
    contacts: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


class UserOut(ORMModel):
    id: int
    username: str
    full_name: str
    role: Role
    contacts: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class MeOut(UserOut):
    permissions: dict[str, Any] = Field(default_factory=dict)


# --- Permissions ---


class PermissionRule(BaseModel):
    section: Section
    can_access: bool = True
    can_create: bool = True
    can_update: bool = True
    can_delete: bool = True
    visible_columns: list[str] = Field(default_factory=list)
    visible_fields: list[str] = Field(default_factory=list)
    required_fields: list[str] = Field(default_factory=list)


class RolePermissionOut(ORMModel):
    id: int
    role: Role
    section: Section
    can_access: bool
    can_create: bool
    can_update: bool
    can_delete: bool
    visible_columns: list[str]
    visible_fields: list[str]
    required_fields: list[str]


class RolePermissionUpdate(BaseModel):
    can_access: Optional[bool] = None
    can_create: Optional[bool] = None
    can_update: Optional[bool] = None
    can_delete: Optional[bool] = None
    visible_columns: Optional[list[str]] = None
    visible_fields: Optional[list[str]] = None
    required_fields: Optional[list[str]] = None


class UserPermissionOut(ORMModel):
    id: int
    user_id: int
    section: Section
    can_access: Optional[bool] = None
    can_create: Optional[bool] = None
    can_update: Optional[bool] = None
    can_delete: Optional[bool] = None
    visible_columns: Optional[list[str]] = None
    visible_fields: Optional[list[str]] = None
    required_fields: Optional[list[str]] = None


class UserPermissionUpsert(BaseModel):
    section: Section
    can_access: Optional[bool] = None
    can_create: Optional[bool] = None
    can_update: Optional[bool] = None
    can_delete: Optional[bool] = None
    visible_columns: Optional[list[str]] = None
    visible_fields: Optional[list[str]] = None
    required_fields: Optional[list[str]] = None


# --- Common list/query ---


class DateTreeNode(BaseModel):
    key: str
    label: str
    count: int
    year: int
    month: Optional[int] = None
    day: Optional[int] = None
    empty: bool = False
    children: list["DateTreeNode"] = Field(default_factory=list)


class ListQuery(BaseModel):
    q: Optional[str] = None
    sort_by: Optional[str] = None
    sort_dir: str = "desc"
    year: Optional[int] = None
    month: Optional[int] = None
    day: Optional[int] = None
    column_filters: dict[str, str] = Field(default_factory=dict)


# --- Dictionaries ---


class ContractBase(BaseModel):
    executor: str = ""
    customer: str = ""
    customer_inn: str = ""
    customer_kpp: str = ""
    executor_id: Optional[int] = None
    customer_id: Optional[int] = None
    contract_number: str = ""
    contract_date: Optional[date] = None
    rate_dt: int = 0
    rate_extra: int = 0
    broker_processing: bool = False
    dt_expenses: int = 0


class ContractCreate(ContractBase):
    pass


class ContractUpdate(BaseModel):
    executor: Optional[str] = None
    customer: Optional[str] = None
    customer_inn: Optional[str] = None
    customer_kpp: Optional[str] = None
    executor_id: Optional[int] = None
    customer_id: Optional[int] = None
    contract_number: Optional[str] = None
    contract_date: Optional[date] = None
    rate_dt: Optional[int] = None
    rate_extra: Optional[int] = None
    broker_processing: Optional[bool] = None
    dt_expenses: Optional[int] = None


class ContractOut(ORMModel, ContractBase):
    id: int
    scan_path: Optional[str] = None
    scan_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class CounterpartyBase(BaseModel):
    name: str = ""
    inn: str = ""
    kpp: str = ""
    contacts: str = ""
    note: str = ""


class CounterpartyCreate(CounterpartyBase):
    pass


class CounterpartyUpdate(BaseModel):
    name: Optional[str] = None
    inn: Optional[str] = None
    kpp: Optional[str] = None
    contacts: Optional[str] = None
    note: Optional[str] = None


class CounterpartyOut(ORMModel, CounterpartyBase):
    id: int
    created_at: datetime
    updated_at: datetime


class EmployeeBase(BaseModel):
    full_name: str = ""
    position: str = ""
    contacts: str = ""
    note: str = ""


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = None
    position: Optional[str] = None
    contacts: Optional[str] = None
    note: Optional[str] = None


class EmployeeOut(ORMModel, EmployeeBase):
    id: int
    created_at: datetime
    updated_at: datetime


class ServiceBase(BaseModel):
    name: str = ""
    price: Decimal = Decimal("0")
    note: str = ""


class ServiceCreate(ServiceBase):
    pass


class ServiceUpdate(BaseModel):
    name: Optional[str] = None
    price: Optional[Decimal] = None
    note: Optional[str] = None


class ServiceOut(ORMModel, ServiceBase):
    id: int
    created_at: datetime
    updated_at: datetime


# --- Cost calculation ---


class DeclarantCostBase(BaseModel):
    dt_number: str = ""
    dt_issue_date: Optional[date] = None
    customer: str = ""
    customer_id: Optional[int] = None
    goods_count: int = 0
    customs_control: str = ""
    client_manager: str = ""
    declarant_name: str = ""
    declarant_user_id: Optional[int] = None
    note: str = ""


class DeclarantCostCreate(DeclarantCostBase):
    pass


class DeclarantCostUpdate(BaseModel):
    dt_number: Optional[str] = None
    dt_issue_date: Optional[date] = None
    customer: Optional[str] = None
    customer_id: Optional[int] = None
    goods_count: Optional[int] = None
    customs_control: Optional[str] = None
    client_manager: Optional[str] = None
    declarant_name: Optional[str] = None
    declarant_user_id: Optional[int] = None
    note: Optional[str] = None


class DeclarantCostOut(ORMModel, DeclarantCostBase):
    id: int
    author_id: int
    author_name: Optional[str] = None
    has_accountant: bool = False
    created_at: datetime
    updated_at: datetime


class RebillLineBase(BaseModel):
    service_name: str = ""
    incoming_invoice: str = ""
    incoming_amount: Decimal = Decimal("0.00")
    outgoing_invoice: str = ""
    outgoing_amount: Decimal = Decimal("0.00")
    payment_status: str = "Не оплачен"
    note: str = ""
    tax_service: Decimal = Decimal("0.00")


class RebillLineCreate(RebillLineBase):
    pass


class RebillLineOut(ORMModel, RebillLineBase):
    id: int


class AccountantCostBase(BaseModel):
    contract_id: Optional[int] = None
    customer_id: Optional[int] = None
    contract_number: str = ""
    contract_date: Optional[date] = None
    invoice_number: str = ""
    act_number: str = ""
    main_sheet_price: int = 0
    extra_goods_qty: int = 0
    extra_goods_price: int = 0
    total_rub: int = 0
    payment_status: str = "Не оплачен"
    note: str = ""
    tax_dt: Decimal = Decimal("0.00")
    bkt_paid: Decimal = Decimal("0.00")
    bkt_unpaid: Decimal = Decimal("0.00")


class AccountantCostCreate(AccountantCostBase):
    declarant_record_id: int
    rebill_lines: list[RebillLineCreate] = Field(default_factory=list)


class AccountantCostUpdate(BaseModel):
    contract_id: Optional[int] = None
    customer_id: Optional[int] = None
    contract_number: Optional[str] = None
    contract_date: Optional[date] = None
    invoice_number: Optional[str] = None
    act_number: Optional[str] = None
    main_sheet_price: Optional[int] = None
    extra_goods_qty: Optional[int] = None
    extra_goods_price: Optional[int] = None
    total_rub: Optional[int] = None
    payment_status: Optional[str] = None
    note: Optional[str] = None
    tax_dt: Optional[Decimal] = None
    bkt_paid: Optional[Decimal] = None
    bkt_unpaid: Optional[Decimal] = None
    rebill_lines: Optional[list[RebillLineCreate]] = None


class AccountantCostOut(ORMModel, AccountantCostBase):
    id: int
    declarant_record_id: int
    author_id: int
    author_name: Optional[str] = None
    customer: str = ""
    dt_number: str = ""
    goods_count: int = 0
    rebill_lines: list[RebillLineOut] = Field(default_factory=list)
    profit: Decimal = Decimal("0.00")
    created_at: datetime
    updated_at: datetime


class FinanceSliceOut(BaseModel):
    dt: Decimal = Decimal("0.00")
    services_out: Decimal = Decimal("0.00")
    services_in: Decimal = Decimal("0.00")
    tax_dt: Decimal = Decimal("0.00")
    tax_services: Decimal = Decimal("0.00")
    bkt: Decimal = Decimal("0.00")
    profit: Decimal = Decimal("0.00")


class AggregatedCostOut(BaseModel):
    declarant_id: int
    dt_number: str = ""
    dt_issue_date: Optional[date] = None
    customer: str = ""
    customer_id: Optional[int] = None
    goods_count: int = 0
    customs_control: str = ""
    client_manager: str = ""
    declarant_name: str = ""
    note: str = ""
    author_id: int
    author_name: Optional[str] = None
    accountant_id: Optional[int] = None
    invoice_number: Optional[str] = None
    act_number: Optional[str] = None
    main_sheet_price: Optional[int] = None
    extra_goods_qty: Optional[int] = None
    extra_goods_price: Optional[int] = None
    total_rub: Optional[int] = None
    payment_status: Optional[str] = None
    accountant_note: Optional[str] = None
    tax_dt: Optional[Decimal] = None
    contract_id: Optional[int] = None
    contract_number: Optional[str] = None
    contract_date: Optional[date] = None
    bkt: Optional[Decimal] = None
    profit: Optional[Decimal] = None
    finance_paid: Optional[FinanceSliceOut] = None
    finance_unpaid: Optional[FinanceSliceOut] = None
    created_at: datetime
    updated_at: datetime


class ContractLookupRequest(BaseModel):
    customer_inn: str = ""
    customer_kpp: str = ""
    contract_number: str = ""
    contract_date: Optional[date] = None


class ContractLookupResult(BaseModel):
    found: bool
    contract: Optional[ContractOut] = None
    ambiguous: bool = False


class ViewSettingsOut(BaseModel):
    show_date_tree: bool = True
    hidden_columns: dict[str, list[str]] = Field(default_factory=dict)
    my_base_card_view: bool = False
    bento_ui: bool = False
    bento_ui_ult: bool = False


class ViewSettingsUpdate(BaseModel):
    show_date_tree: Optional[bool] = None
    hidden_columns: Optional[dict[str, list[str]]] = None
    my_base_card_view: Optional[bool] = None
    bento_ui: Optional[bool] = None
    bento_ui_ult: Optional[bool] = None