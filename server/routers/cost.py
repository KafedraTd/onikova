from __future__ import annotations

import json
from datetime import datetime
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from server.auth import get_current_user, get_user_perms
from server.database import get_db
from server.models import AccountantCostRecord, Counterparty, DeclarantCostRecord, RebillLine, User
from server.permissions import require_section_access
from server.query_utils import apply_column_filters, apply_date_filters, apply_sort, apply_text_search, build_date_tree
from shared.constants import Role, Section
from shared.schemas import (
    AccountantCostCreate,
    AccountantCostOut,
    AccountantCostUpdate,
    AggregatedCostOut,
    DateTreeNode,
    DeclarantCostCreate,
    DeclarantCostOut,
    DeclarantCostUpdate,
    FinanceSliceOut,
    RebillLineOut,
)

router = APIRouter(prefix="/api/cost", tags=["cost"])


def _parse_filters(raw: Optional[str]) -> dict[str, str]:
    if not raw:
        return {}
    try:
        return {str(k): str(v) for k, v in json.loads(raw).items()}
    except json.JSONDecodeError:
        return {}


def _d(value) -> Decimal:
    try:
        return Decimal(str(value or 0))
    except Exception:
        return Decimal("0")


def _profit_for_slice(
    *,
    dt: Decimal,
    services_out: Decimal,
    services_in: Decimal,
    tax_dt: Decimal,
    tax_services: Decimal,
    bkt: Decimal,
) -> Decimal:
    """Прибыль = ДТ + Услуги исх. − Услуги вх. − Налог за ДТ − Налог за услуги − БКТ."""
    return dt + services_out - services_in - tax_dt - tax_services - bkt


def _finance_slices(row: AccountantCostRecord) -> tuple[FinanceSliceOut, FinanceSliceOut]:
    """Paid / unpaid finance slices for director views."""
    paid_status = "Оплачен"
    bkt_paid = _d(getattr(row, "bkt_paid", 0))
    bkt_unpaid = _d(getattr(row, "bkt_unpaid", 0))
    invoice_paid = (row.payment_status or "") == paid_status
    dt_paid = _d(row.total_rub) if invoice_paid else Decimal("0")
    dt_unpaid = _d(row.total_rub) if not invoice_paid else Decimal("0")
    tax_paid = _d(row.tax_dt) if invoice_paid else Decimal("0")
    tax_unpaid = _d(row.tax_dt) if not invoice_paid else Decimal("0")
    out_paid = inn_paid = tax_svc_paid = Decimal("0")
    out_unpaid = inn_unpaid = tax_svc_unpaid = Decimal("0")
    for line in row.rebill_lines or []:
        if (line.payment_status or "") == paid_status:
            out_paid += _d(line.outgoing_amount)
            inn_paid += _d(line.incoming_amount)
            tax_svc_paid += _d(line.tax_service)
        else:
            out_unpaid += _d(line.outgoing_amount)
            inn_unpaid += _d(line.incoming_amount)
            tax_svc_unpaid += _d(line.tax_service)
    paid = FinanceSliceOut(
        dt=dt_paid,
        services_out=out_paid,
        services_in=inn_paid,
        tax_dt=tax_paid,
        tax_services=tax_svc_paid,
        bkt=bkt_paid,
        profit=_profit_for_slice(
            dt=dt_paid,
            services_out=out_paid,
            services_in=inn_paid,
            tax_dt=tax_paid,
            tax_services=tax_svc_paid,
            bkt=bkt_paid,
        ),
    )
    unpaid = FinanceSliceOut(
        dt=dt_unpaid,
        services_out=out_unpaid,
        services_in=inn_unpaid,
        tax_dt=tax_unpaid,
        tax_services=tax_svc_unpaid,
        bkt=bkt_unpaid,
        profit=_profit_for_slice(
            dt=dt_unpaid,
            services_out=out_unpaid,
            services_in=inn_unpaid,
            tax_dt=tax_unpaid,
            tax_services=tax_svc_unpaid,
            bkt=bkt_unpaid,
        ),
    )
    return paid, unpaid


def _finance_totals(row: AccountantCostRecord) -> tuple[Decimal, Decimal]:
    """(bkt_total, profit_total) по оплаченным и неоплаченным срезам."""
    paid, unpaid = _finance_slices(row)
    return paid.bkt + unpaid.bkt, paid.profit + unpaid.profit


def _declarant_out(row: DeclarantCostRecord) -> DeclarantCostOut:
    return DeclarantCostOut(
        id=row.id,
        author_id=row.author_id,
        author_name=row.author.full_name if row.author else None,
        dt_number=row.dt_number,
        dt_issue_date=row.dt_issue_date,
        customer=row.customer,
        customer_id=row.customer_id,
        goods_count=row.goods_count,
        customs_control=row.customs_control,
        client_manager=row.client_manager,
        declarant_name=row.declarant_name,
        declarant_user_id=row.declarant_user_id,
        note=row.note,
        has_accountant=row.accountant_record is not None,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _accountant_out(row: AccountantCostRecord) -> AccountantCostOut:
    d = row.declarant_record
    _bkt, profit = _finance_totals(row)
    return AccountantCostOut(
        id=row.id,
        declarant_record_id=row.declarant_record_id,
        author_id=row.author_id,
        author_name=row.author.full_name if row.author else None,
        customer=d.customer if d else "",
        customer_id=row.customer_id or (d.customer_id if d else None),
        dt_number=d.dt_number if d else "",
        goods_count=d.goods_count if d else 0,
        contract_id=row.contract_id,
        contract_number=row.contract_number,
        contract_date=row.contract_date,
        invoice_number=row.invoice_number,
        act_number=row.act_number,
        main_sheet_price=row.main_sheet_price,
        extra_goods_qty=row.extra_goods_qty,
        extra_goods_price=row.extra_goods_price,
        total_rub=row.total_rub,
        payment_status=row.payment_status,
        note=row.note,
        tax_dt=row.tax_dt,
        bkt_paid=_d(getattr(row, "bkt_paid", 0)),
        bkt_unpaid=_d(getattr(row, "bkt_unpaid", 0)),
        rebill_lines=[RebillLineOut.model_validate(x) for x in row.rebill_lines],
        profit=profit,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _scope_declarant_query(query, user: User):
    if user.role == Role.DIRECTOR.value:
        return query
    if user.role == Role.ACCOUNTANT.value:
        return query  # accountant sees all declarant records
    return query.filter(DeclarantCostRecord.author_id == user.id)


def _scope_accountant_query(query, user: User):
    if user.role == Role.DIRECTOR.value:
        return query
    if user.role == Role.ACCOUNTANT.value:
        return query  # sees all accountant records (own + others); plan: own + all declarant
    # declarant should not list accountant table directly typically
    return query.filter(AccountantCostRecord.id == -1)


@router.get("/declarant/date-tree", response_model=list[DateTreeNode])
def declarant_date_tree(
    user: User = Depends(get_current_user),
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
):
    require_section_access(perms, Section.COST)
    q = db.query(DeclarantCostRecord.created_at)
    q = _scope_declarant_query(q, user)
    return build_date_tree([r[0] for r in q.all()])


@router.get("/declarant", response_model=list[DeclarantCostOut])
def list_declarant(
    q: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_dir: str = "desc",
    year: Optional[int] = None,
    month: Optional[int] = None,
    day: Optional[int] = None,
    filters: Optional[str] = None,
    user: User = Depends(get_current_user),
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
):
    require_section_access(perms, Section.COST)
    query = db.query(DeclarantCostRecord).options(
        joinedload(DeclarantCostRecord.author),
        joinedload(DeclarantCostRecord.accountant_record),
    )
    query = _scope_declarant_query(query, user)
    query = apply_date_filters(query, DeclarantCostRecord, year, month, day)
    cols = [
        DeclarantCostRecord.dt_number,
        DeclarantCostRecord.customer,
        DeclarantCostRecord.customs_control,
        DeclarantCostRecord.client_manager,
        DeclarantCostRecord.declarant_name,
        DeclarantCostRecord.note,
    ]
    query = apply_text_search(query, cols, q)
    query = apply_column_filters(query, DeclarantCostRecord, _parse_filters(filters))
    query = apply_sort(query, DeclarantCostRecord, sort_by, sort_dir)
    return [_declarant_out(r) for r in query.all()]


@router.post("/declarant", response_model=DeclarantCostOut)
def create_declarant(
    payload: DeclarantCostCreate,
    user: User = Depends(get_current_user),
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
):
    require_section_access(perms, Section.COST, "create")
    if user.role == Role.ACCOUNTANT.value:
        # accountants typically create via accountant form linked to declarant row
        pass
    data = payload.model_dump()
    if data.get("customer_id"):
        cp = db.get(Counterparty, data["customer_id"])
        if cp:
            data["customer"] = cp.name
    if data.get("declarant_user_id"):
        du = db.get(User, data["declarant_user_id"])
        if du:
            data["declarant_name"] = du.full_name
    row = DeclarantCostRecord(author_id=user.id, **data)
    if not row.declarant_name and user.role == Role.DECLARANT.value:
        row.declarant_name = user.full_name
        row.declarant_user_id = user.id
    db.add(row)
    db.commit()
    db.refresh(row)
    row = (
        db.query(DeclarantCostRecord)
        .options(joinedload(DeclarantCostRecord.author), joinedload(DeclarantCostRecord.accountant_record))
        .get(row.id)
    )
    return _declarant_out(row)


@router.put("/declarant/{item_id}", response_model=DeclarantCostOut)
def update_declarant(
    item_id: int,
    payload: DeclarantCostUpdate,
    user: User = Depends(get_current_user),
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
):
    require_section_access(perms, Section.COST, "update")
    row = db.get(DeclarantCostRecord, item_id)
    if not row:
        raise HTTPException(404, "Запись не найдена")
    if user.role == Role.DECLARANT.value and row.author_id != user.id:
        raise HTTPException(403, "Нельзя редактировать чужую запись")
    data = payload.model_dump(exclude_unset=True)
    if data.get("customer_id"):
        cp = db.get(Counterparty, data["customer_id"])
        if cp:
            data["customer"] = cp.name
    if data.get("declarant_user_id"):
        du = db.get(User, data["declarant_user_id"])
        if du:
            data["declarant_name"] = du.full_name
    for k, v in data.items():
        setattr(row, k, v)
    db.commit()
    row = (
        db.query(DeclarantCostRecord)
        .options(joinedload(DeclarantCostRecord.author), joinedload(DeclarantCostRecord.accountant_record))
        .get(item_id)
    )
    return _declarant_out(row)


@router.delete("/declarant/{item_id}")
def delete_declarant(
    item_id: int,
    user: User = Depends(get_current_user),
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
):
    require_section_access(perms, Section.COST, "delete")
    row = db.get(DeclarantCostRecord, item_id)
    if not row:
        raise HTTPException(404, "Запись не найдена")
    if user.role == Role.DECLARANT.value and row.author_id != user.id:
        raise HTTPException(403, "Нельзя удалить чужую запись")
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.get("/accountant/date-tree", response_model=list[DateTreeNode])
def accountant_date_tree(
    user: User = Depends(get_current_user),
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
):
    require_section_access(perms, Section.COST)
    q = db.query(AccountantCostRecord.created_at)
    q = _scope_accountant_query(q, user)
    return build_date_tree([r[0] for r in q.all()])


@router.get("/accountant", response_model=list[AccountantCostOut])
def list_accountant(
    q: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_dir: str = "desc",
    year: Optional[int] = None,
    month: Optional[int] = None,
    day: Optional[int] = None,
    filters: Optional[str] = None,
    user: User = Depends(get_current_user),
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
):
    require_section_access(perms, Section.COST)
    query = db.query(AccountantCostRecord).options(
        joinedload(AccountantCostRecord.author),
        joinedload(AccountantCostRecord.declarant_record),
        joinedload(AccountantCostRecord.rebill_lines),
    )
    query = _scope_accountant_query(query, user)
    query = apply_date_filters(query, AccountantCostRecord, year, month, day)
    cols = [
        AccountantCostRecord.invoice_number,
        AccountantCostRecord.act_number,
        AccountantCostRecord.contract_number,
        AccountantCostRecord.note,
        AccountantCostRecord.payment_status,
    ]
    query = apply_text_search(query, cols, q)
    query = apply_column_filters(query, AccountantCostRecord, _parse_filters(filters))
    query = apply_sort(query, AccountantCostRecord, sort_by, sort_dir)
    return [_accountant_out(r) for r in query.all()]


@router.get("/accountant/by-declarant/{declarant_id}", response_model=Optional[AccountantCostOut])
def get_by_declarant(
    declarant_id: int,
    user: User = Depends(get_current_user),
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
):
    require_section_access(perms, Section.COST)
    if user.role == Role.DECLARANT.value:
        raise HTTPException(403, "Недостаточно прав")
    row = (
        db.query(AccountantCostRecord)
        .options(
            joinedload(AccountantCostRecord.author),
            joinedload(AccountantCostRecord.declarant_record),
            joinedload(AccountantCostRecord.rebill_lines),
        )
        .filter(AccountantCostRecord.declarant_record_id == declarant_id)
        .first()
    )
    return _accountant_out(row) if row else None


@router.post("/accountant", response_model=AccountantCostOut)
def create_accountant(
    payload: AccountantCostCreate,
    user: User = Depends(get_current_user),
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
):
    require_section_access(perms, Section.COST, "create")
    if user.role == Role.DECLARANT.value:
        raise HTTPException(403, "Декларант не может создавать бухгалтерские записи")
    decl = db.get(DeclarantCostRecord, payload.declarant_record_id)
    if not decl:
        raise HTTPException(404, "Запись декларанта не найдена")
    existing = (
        db.query(AccountantCostRecord)
        .filter(AccountantCostRecord.declarant_record_id == payload.declarant_record_id)
        .first()
    )
    if existing:
        raise HTTPException(400, "Бухгалтерская запись для этой ДТ уже существует")
    data = payload.model_dump()
    lines = data.pop("rebill_lines", [])
    data.pop("declarant_record_id")
    row = AccountantCostRecord(
        declarant_record_id=payload.declarant_record_id,
        author_id=user.id,
        **data,
    )
    db.add(row)
    db.flush()
    for line in lines:
        db.add(RebillLine(accountant_record_id=row.id, **line))
    db.commit()
    row = (
        db.query(AccountantCostRecord)
        .options(
            joinedload(AccountantCostRecord.author),
            joinedload(AccountantCostRecord.declarant_record),
            joinedload(AccountantCostRecord.rebill_lines),
        )
        .get(row.id)
    )
    return _accountant_out(row)


@router.put("/accountant/{item_id}", response_model=AccountantCostOut)
def update_accountant(
    item_id: int,
    payload: AccountantCostUpdate,
    user: User = Depends(get_current_user),
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
):
    require_section_access(perms, Section.COST, "update")
    if user.role == Role.DECLARANT.value:
        raise HTTPException(403, "Недостаточно прав")
    row = db.get(AccountantCostRecord, item_id)
    if not row:
        raise HTTPException(404, "Запись не найдена")
    data = payload.model_dump(exclude_unset=True)
    lines = data.pop("rebill_lines", None)
    for k, v in data.items():
        setattr(row, k, v)
    if lines is not None:
        row.rebill_lines.clear()
        db.flush()
        for line in lines:
            row.rebill_lines.append(RebillLine(**line))
    db.commit()
    row = (
        db.query(AccountantCostRecord)
        .options(
            joinedload(AccountantCostRecord.author),
            joinedload(AccountantCostRecord.declarant_record),
            joinedload(AccountantCostRecord.rebill_lines),
        )
        .get(item_id)
    )
    return _accountant_out(row)


@router.delete("/accountant/{item_id}")
def delete_accountant(
    item_id: int,
    user: User = Depends(get_current_user),
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
):
    require_section_access(perms, Section.COST, "delete")
    if user.role == Role.DECLARANT.value:
        raise HTTPException(403, "Недостаточно прав")
    row = db.get(AccountantCostRecord, item_id)
    if not row:
        raise HTTPException(404, "Запись не найдена")
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.get("/aggregated/date-tree", response_model=list[DateTreeNode])
def aggregated_date_tree(
    user: User = Depends(get_current_user),
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
):
    require_section_access(perms, Section.COST)
    q = db.query(DeclarantCostRecord.created_at)
    q = _scope_declarant_query(q, user)
    return build_date_tree([r[0] for r in q.all()])


@router.get("/aggregated", response_model=list[AggregatedCostOut])
def list_aggregated(
    q: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_dir: str = "desc",
    year: Optional[int] = None,
    month: Optional[int] = None,
    day: Optional[int] = None,
    filters: Optional[str] = None,
    user: User = Depends(get_current_user),
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
):
    """Director / accountant view: declarant rows joined with accountant data."""
    require_section_access(perms, Section.COST)
    if user.role == Role.DECLARANT.value:
        raise HTTPException(403, "Для декларанта используйте /declarant")
    query = db.query(DeclarantCostRecord).options(
        joinedload(DeclarantCostRecord.author),
        joinedload(DeclarantCostRecord.accountant_record).joinedload(AccountantCostRecord.rebill_lines),
    )
    query = _scope_declarant_query(query, user)
    query = apply_date_filters(query, DeclarantCostRecord, year, month, day)
    cols = [
        DeclarantCostRecord.dt_number,
        DeclarantCostRecord.customer,
        DeclarantCostRecord.declarant_name,
        DeclarantCostRecord.note,
    ]
    query = apply_text_search(query, cols, q)
    query = apply_column_filters(query, DeclarantCostRecord, _parse_filters(filters))
    query = apply_sort(query, DeclarantCostRecord, sort_by or "created_at", sort_dir)
    result: list[AggregatedCostOut] = []
    for d in query.all():
        a = d.accountant_record
        bkt = profit = None
        finance_paid = finance_unpaid = None
        if a is not None:
            finance_paid, finance_unpaid = _finance_slices(a)
            bkt = finance_paid.bkt + finance_unpaid.bkt
            profit = finance_paid.profit + finance_unpaid.profit
        result.append(
            AggregatedCostOut(
                declarant_id=d.id,
                dt_number=d.dt_number,
                dt_issue_date=d.dt_issue_date,
                customer=d.customer,
                customer_id=d.customer_id,
                goods_count=d.goods_count,
                customs_control=d.customs_control,
                client_manager=d.client_manager,
                declarant_name=d.declarant_name,
                note=d.note,
                author_id=d.author_id,
                author_name=d.author.full_name if d.author else None,
                accountant_id=a.id if a else None,
                invoice_number=a.invoice_number if a else None,
                act_number=a.act_number if a else None,
                main_sheet_price=a.main_sheet_price if a else None,
                extra_goods_qty=a.extra_goods_qty if a else None,
                extra_goods_price=a.extra_goods_price if a else None,
                total_rub=a.total_rub if a else None,
                payment_status=a.payment_status if a else None,
                accountant_note=a.note if a else None,
                tax_dt=a.tax_dt if a else None,
                contract_id=a.contract_id if a else None,
                contract_number=a.contract_number if a else None,
                contract_date=a.contract_date if a else None,
                bkt=bkt,
                profit=profit,
                finance_paid=finance_paid,
                finance_unpaid=finance_unpaid,
                created_at=d.created_at,
                updated_at=max(d.updated_at, a.updated_at) if a else d.updated_at,
            )
        )
    return result