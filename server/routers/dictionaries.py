from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from server.auth import get_current_user, get_user_perms
from server.config import settings
from server.database import get_db
from server.models import Contract, Counterparty, Employee, Service, User
from server.permissions import require_section_access
from server.query_utils import (
    apply_column_filters,
    apply_date_filters,
    apply_sort,
    apply_text_search,
    build_date_tree,
)
from shared.constants import Section
from shared.schemas import (
    ContractCreate,
    ContractLookupRequest,
    ContractLookupResult,
    ContractOut,
    ContractUpdate,
    CounterpartyCreate,
    CounterpartyOut,
    CounterpartyUpdate,
    DateTreeNode,
    EmployeeCreate,
    EmployeeOut,
    EmployeeUpdate,
    ServiceCreate,
    ServiceOut,
    ServiceUpdate,
)

router = APIRouter(prefix="/api/dictionaries", tags=["dictionaries"])


def _parse_filters(raw: Optional[str]) -> dict[str, str]:
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return {str(k): str(v) for k, v in data.items()}
    except json.JSONDecodeError:
        return {}


def _list_query(
    db: Session,
    model,
    search_cols: list,
    q: Optional[str],
    sort_by: Optional[str],
    sort_dir: str,
    year: Optional[int],
    month: Optional[int],
    day: Optional[int],
    column_filters: dict[str, str],
):
    query = db.query(model)
    query = apply_date_filters(query, model, year, month, day)
    query = apply_text_search(query, search_cols, q)
    query = apply_column_filters(query, model, column_filters)
    query = apply_sort(query, model, sort_by, sort_dir)
    return query.all()


def _date_tree(db: Session, model) -> list[DateTreeNode]:
    rows = [r[0] for r in db.query(model.created_at).all()]
    return build_date_tree(rows)


# ----- Contracts -----


@router.get("/contracts/date-tree", response_model=list[DateTreeNode])
def contracts_date_tree(
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    require_section_access(perms, Section.CONTRACTS)
    return _date_tree(db, Contract)


@router.get("/contracts", response_model=list[ContractOut])
def list_contracts(
    q: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_dir: str = "desc",
    year: Optional[int] = None,
    month: Optional[int] = None,
    day: Optional[int] = None,
    filters: Optional[str] = None,
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    require_section_access(perms, Section.CONTRACTS)
    cols = [
        Contract.executor,
        Contract.customer,
        Contract.customer_inn,
        Contract.customer_kpp,
        Contract.contract_number,
    ]
    return _list_query(db, Contract, cols, q, sort_by, sort_dir, year, month, day, _parse_filters(filters))


def _sync_contract_party_names(db: Session, data: dict) -> dict:
    """Keep denormalized names/INN/KPP in sync with counterparty ids."""
    if data.get("customer_id"):
        cp = db.get(Counterparty, data["customer_id"])
        if cp:
            data["customer"] = cp.name
            data["customer_inn"] = cp.inn
            data["customer_kpp"] = cp.kpp
    if data.get("executor_id"):
        ex = db.get(Counterparty, data["executor_id"])
        if ex:
            data["executor"] = ex.name
    return data


@router.post("/contracts", response_model=ContractOut)
def create_contract(
    payload: ContractCreate,
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    require_section_access(perms, Section.CONTRACTS, "create")
    data = _sync_contract_party_names(db, payload.model_dump())
    row = Contract(**data)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.put("/contracts/{item_id}", response_model=ContractOut)
def update_contract(
    item_id: int,
    payload: ContractUpdate,
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    require_section_access(perms, Section.CONTRACTS, "update")
    row = db.get(Contract, item_id)
    if not row:
        raise HTTPException(404, "Договор не найден")
    data = _sync_contract_party_names(db, payload.model_dump(exclude_unset=True))
    for key, value in data.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/contracts/{item_id}")
def delete_contract(
    item_id: int,
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    require_section_access(perms, Section.CONTRACTS, "delete")
    row = db.get(Contract, item_id)
    if not row:
        raise HTTPException(404, "Договор не найден")
    if row.scan_path:
        path = Path(row.scan_path)
        if path.exists():
            path.unlink(missing_ok=True)
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.post("/contracts/{item_id}/scan", response_model=ContractOut)
async def upload_contract_scan(
    item_id: int,
    file: UploadFile = File(...),
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    require_section_access(perms, Section.CONTRACTS, "update")
    row = db.get(Contract, item_id)
    if not row:
        raise HTTPException(404, "Договор не найден")
    dest_dir = settings.data_dir / "files" / "contracts"
    dest_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(file.filename or "scan.bin").suffix
    fname = f"{item_id}_{uuid.uuid4().hex}{suffix}"
    dest = dest_dir / fname
    with dest.open("wb") as out:
        shutil.copyfileobj(file.file, out)
    if row.scan_path:
        old = Path(row.scan_path)
        if old.exists():
            old.unlink(missing_ok=True)
    row.scan_path = str(dest)
    row.scan_name = file.filename
    db.commit()
    db.refresh(row)
    return row


@router.get("/contracts/{item_id}/scan")
def download_contract_scan(
    item_id: int,
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    require_section_access(perms, Section.CONTRACTS)
    row = db.get(Contract, item_id)
    if not row or not row.scan_path:
        raise HTTPException(404, "Файл не найден")
    path = Path(row.scan_path)
    if not path.exists():
        raise HTTPException(404, "Файл не найден")
    return FileResponse(path, filename=row.scan_name or path.name)


@router.post("/contracts/lookup", response_model=ContractLookupResult)
def lookup_contract(
    payload: ContractLookupRequest,
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    require_section_access(perms, Section.CONTRACTS)
    q = db.query(Contract).filter(
        Contract.customer_inn == payload.customer_inn,
        Contract.customer_kpp == payload.customer_kpp,
        Contract.contract_number == payload.contract_number,
    )
    if payload.contract_date is not None:
        q = q.filter(Contract.contract_date == payload.contract_date)
    rows = q.all()
    if not rows:
        return ContractLookupResult(found=False)
    if len(rows) > 1:
        return ContractLookupResult(found=False, ambiguous=True)
    return ContractLookupResult(found=True, contract=ContractOut.model_validate(rows[0]))


def _has_any_section(perms: dict, *sections: Section) -> bool:
    return any(perms.get(s.value, {}).get("can_access") for s in sections)


def _require_lookup_access(perms: dict) -> None:
    if not _has_any_section(
        perms, Section.CONTRACTS, Section.COUNTERPARTIES, Section.COST, Section.SERVICES
    ):
        raise HTTPException(403, "Нет доступа")


@router.get("/counterparties/options", response_model=list[CounterpartyOut])
def counterparties_options(
    q: Optional[str] = None,
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
    _u=Depends(get_current_user),
):
    """Список контрагентов для автокомплита (COST / справочники)."""
    _require_lookup_access(perms)
    cols = [Counterparty.name, Counterparty.inn, Counterparty.kpp, Counterparty.contacts, Counterparty.note]
    return _list_query(db, Counterparty, cols, q, "name", "asc", None, None, None, {})


@router.get("/services/options", response_model=list[str])
def services_options(
    q: Optional[str] = None,
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
    _u=Depends(get_current_user),
):
    """Уникальные наименования услуг для формы перевыставления (COST / Услуги)."""
    _require_lookup_access(perms)
    query = db.query(Service.name)
    if q and q.strip():
        query = query.filter(Service.name.ilike(f"%{q.strip()}%"))
    names: list[str] = []
    seen: set[str] = set()
    for (raw,) in query.order_by(Service.name.asc()).all():
        name = (raw or "").strip()
        if not name or name in seen:
            continue
        seen.add(name)
        names.append(name)
    return names


@router.get("/contracts/by-customer", response_model=list[ContractOut])
def contracts_by_customer(
    customer_id: Optional[int] = None,
    customer_name: Optional[str] = None,
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
    _u=Depends(get_current_user),
):
    """Договоры заказчика для формы бухгалтера."""
    _require_lookup_access(perms)
    query = db.query(Contract)
    if customer_id is not None:
        query = query.filter(Contract.customer_id == customer_id)
    elif customer_name:
        query = query.filter(Contract.customer == customer_name)
    else:
        return []
    return query.order_by(Contract.contract_date.desc(), Contract.id.desc()).all()


# ----- Counterparties -----


@router.get("/counterparties/date-tree", response_model=list[DateTreeNode])
def counterparties_date_tree(perms: dict = Depends(get_user_perms), db: Session = Depends(get_db), _u=Depends(get_current_user)):
    require_section_access(perms, Section.COUNTERPARTIES)
    return _date_tree(db, Counterparty)


@router.get("/counterparties", response_model=list[CounterpartyOut])
def list_counterparties(
    q: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_dir: str = "desc",
    year: Optional[int] = None,
    month: Optional[int] = None,
    day: Optional[int] = None,
    filters: Optional[str] = None,
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
    _u=Depends(get_current_user),
):
    require_section_access(perms, Section.COUNTERPARTIES)
    cols = [Counterparty.name, Counterparty.inn, Counterparty.kpp, Counterparty.contacts, Counterparty.note]
    return _list_query(db, Counterparty, cols, q, sort_by, sort_dir, year, month, day, _parse_filters(filters))


@router.post("/counterparties", response_model=CounterpartyOut)
def create_counterparty(payload: CounterpartyCreate, perms: dict = Depends(get_user_perms), db: Session = Depends(get_db), _u=Depends(get_current_user)):
    require_section_access(perms, Section.COUNTERPARTIES, "create")
    row = Counterparty(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.put("/counterparties/{item_id}", response_model=CounterpartyOut)
def update_counterparty(item_id: int, payload: CounterpartyUpdate, perms: dict = Depends(get_user_perms), db: Session = Depends(get_db), _u=Depends(get_current_user)):
    require_section_access(perms, Section.COUNTERPARTIES, "update")
    row = db.get(Counterparty, item_id)
    if not row:
        raise HTTPException(404, "Контрагент не найден")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(row, k, v)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/counterparties/{item_id}")
def delete_counterparty(item_id: int, perms: dict = Depends(get_user_perms), db: Session = Depends(get_db), _u=Depends(get_current_user)):
    require_section_access(perms, Section.COUNTERPARTIES, "delete")
    row = db.get(Counterparty, item_id)
    if not row:
        raise HTTPException(404, "Контрагент не найден")
    db.delete(row)
    db.commit()
    return {"ok": True}


# ----- Employees -----


@router.get("/employees/date-tree", response_model=list[DateTreeNode])
def employees_date_tree(perms: dict = Depends(get_user_perms), db: Session = Depends(get_db), _u=Depends(get_current_user)):
    require_section_access(perms, Section.EMPLOYEES)
    return _date_tree(db, Employee)


@router.get("/employees", response_model=list[EmployeeOut])
def list_employees(
    q: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_dir: str = "desc",
    year: Optional[int] = None,
    month: Optional[int] = None,
    day: Optional[int] = None,
    filters: Optional[str] = None,
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
    _u=Depends(get_current_user),
):
    require_section_access(perms, Section.EMPLOYEES)
    cols = [Employee.full_name, Employee.position, Employee.contacts, Employee.note]
    return _list_query(db, Employee, cols, q, sort_by, sort_dir, year, month, day, _parse_filters(filters))


@router.post("/employees", response_model=EmployeeOut)
def create_employee(payload: EmployeeCreate, perms: dict = Depends(get_user_perms), db: Session = Depends(get_db), _u=Depends(get_current_user)):
    require_section_access(perms, Section.EMPLOYEES, "create")
    row = Employee(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.put("/employees/{item_id}", response_model=EmployeeOut)
def update_employee(item_id: int, payload: EmployeeUpdate, perms: dict = Depends(get_user_perms), db: Session = Depends(get_db), _u=Depends(get_current_user)):
    require_section_access(perms, Section.EMPLOYEES, "update")
    row = db.get(Employee, item_id)
    if not row:
        raise HTTPException(404, "Сотрудник не найден")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(row, k, v)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/employees/{item_id}")
def delete_employee(item_id: int, perms: dict = Depends(get_user_perms), db: Session = Depends(get_db), _u=Depends(get_current_user)):
    require_section_access(perms, Section.EMPLOYEES, "delete")
    row = db.get(Employee, item_id)
    if not row:
        raise HTTPException(404, "Сотрудник не найден")
    db.delete(row)
    db.commit()
    return {"ok": True}


# ----- Services -----


@router.get("/services/date-tree", response_model=list[DateTreeNode])
def services_date_tree(perms: dict = Depends(get_user_perms), db: Session = Depends(get_db), _u=Depends(get_current_user)):
    require_section_access(perms, Section.SERVICES)
    return _date_tree(db, Service)


@router.get("/services", response_model=list[ServiceOut])
def list_services(
    q: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_dir: str = "desc",
    year: Optional[int] = None,
    month: Optional[int] = None,
    day: Optional[int] = None,
    filters: Optional[str] = None,
    perms: dict = Depends(get_user_perms),
    db: Session = Depends(get_db),
    _u=Depends(get_current_user),
):
    require_section_access(perms, Section.SERVICES)
    cols = [Service.name, Service.note]
    return _list_query(db, Service, cols, q, sort_by, sort_dir, year, month, day, _parse_filters(filters))


@router.post("/services", response_model=ServiceOut)
def create_service(payload: ServiceCreate, perms: dict = Depends(get_user_perms), db: Session = Depends(get_db), _u=Depends(get_current_user)):
    require_section_access(perms, Section.SERVICES, "create")
    row = Service(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.put("/services/{item_id}", response_model=ServiceOut)
def update_service(item_id: int, payload: ServiceUpdate, perms: dict = Depends(get_user_perms), db: Session = Depends(get_db), _u=Depends(get_current_user)):
    require_section_access(perms, Section.SERVICES, "update")
    row = db.get(Service, item_id)
    if not row:
        raise HTTPException(404, "Услуга не найдена")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(row, k, v)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/services/{item_id}")
def delete_service(item_id: int, perms: dict = Depends(get_user_perms), db: Session = Depends(get_db), _u=Depends(get_current_user)):
    require_section_access(perms, Section.SERVICES, "delete")
    row = db.get(Service, item_id)
    if not row:
        raise HTTPException(404, "Услуга не найдена")
    db.delete(row)
    db.commit()
    return {"ok": True}