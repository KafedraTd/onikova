from copy import deepcopy
from typing import Any, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from server.models import RolePermission, User, UserPermission
from shared.constants import (
    ACCOUNTANT_COST_FIELDS,
    CONTRACT_FIELDS,
    COUNTERPARTY_FIELDS,
    DECLARANT_COST_FIELDS,
    EMPLOYEE_FIELDS,
    Role,
    SERVICE_FIELDS,
    Section,
)


DEFAULT_FIELDS: dict[Section, list[str]] = {
    Section.CONTRACTS: CONTRACT_FIELDS,
    Section.COUNTERPARTIES: COUNTERPARTY_FIELDS,
    Section.EMPLOYEES: EMPLOYEE_FIELDS,
    Section.SERVICES: SERVICE_FIELDS,
    Section.COST: DECLARANT_COST_FIELDS,
    Section.EXPENSES: ["created_at", "updated_at"],
    Section.SALARY: ["created_at", "updated_at"],
    Section.VACATIONS: ["created_at", "updated_at"],
    Section.PROFIT: ["created_at", "updated_at"],
    Section.USERS: ["username", "full_name", "role", "contacts", "is_active", "created_at", "updated_at"],
    Section.PERMISSIONS: [],
}


def _default_rule(role: Role, section: Section) -> dict[str, Any]:
    fields = list(DEFAULT_FIELDS.get(section, []))
    is_stub = section in {Section.EXPENSES, Section.SALARY, Section.VACATIONS, Section.PROFIT}
    is_admin_only = section in {Section.USERS, Section.PERMISSIONS}

    if role == Role.DIRECTOR:
        return {
            "can_access": True,
            "can_create": not is_stub,
            "can_update": not is_stub,
            "can_delete": not is_stub,
            "visible_columns": fields,
            "visible_fields": fields,
            "required_fields": [],
        }

    if is_admin_only:
        return {
            "can_access": False,
            "can_create": False,
            "can_update": False,
            "can_delete": False,
            "visible_columns": [],
            "visible_fields": [],
            "required_fields": [],
        }

    if section == Section.COST:
        if role == Role.DECLARANT:
            cols = list(DECLARANT_COST_FIELDS)
            return {
                "can_access": True,
                "can_create": True,
                "can_update": True,
                "can_delete": True,
                "visible_columns": cols,
                "visible_fields": cols,
                "required_fields": ["dt_number", "customer"],
            }
        if role == Role.ACCOUNTANT:
            cols = list(ACCOUNTANT_COST_FIELDS)
            # accountant also sees declarant aggregate columns
            for f in DECLARANT_COST_FIELDS:
                if f not in cols:
                    cols.append(f)
            return {
                "can_access": True,
                "can_create": True,
                "can_update": True,
                "can_delete": False,
                "visible_columns": cols,
                "visible_fields": cols,
                "required_fields": [],
            }

    # dictionaries for accountant/declarant: read+write by default
    if section in {Section.CONTRACTS, Section.COUNTERPARTIES, Section.EMPLOYEES, Section.SERVICES}:
        return {
            "can_access": True,
            "can_create": True,
            "can_update": True,
            "can_delete": role != Role.DECLARANT,
            "visible_columns": fields,
            "visible_fields": fields,
            "required_fields": [],
        }

    return {
        "can_access": True,
        "can_create": False,
        "can_update": False,
        "can_delete": False,
        "visible_columns": fields,
        "visible_fields": fields,
        "required_fields": [],
    }


def seed_role_permissions(db: Session) -> None:
    for role in Role:
        for section in Section:
            existing = (
                db.query(RolePermission)
                .filter(RolePermission.role == role.value, RolePermission.section == section.value)
                .first()
            )
            if existing:
                continue
            rule = _default_rule(role, section)
            db.add(
                RolePermission(
                    role=role.value,
                    section=section.value,
                    can_access=rule["can_access"],
                    can_create=rule["can_create"],
                    can_update=rule["can_update"],
                    can_delete=rule["can_delete"],
                    visible_columns=rule["visible_columns"],
                    visible_fields=rule["visible_fields"],
                    required_fields=rule["required_fields"],
                )
            )
    db.commit()


def _merge_override(base: dict[str, Any], override: Optional[UserPermission]) -> dict[str, Any]:
    result = deepcopy(base)
    if not override:
        return result
    for key in ("can_access", "can_create", "can_update", "can_delete"):
        val = getattr(override, key)
        if val is not None:
            result[key] = val
    for key in ("visible_columns", "visible_fields", "required_fields"):
        val = getattr(override, key)
        if val is not None:
            result[key] = list(val)
    return result


def effective_permissions(db: Session, user: User) -> dict[str, dict[str, Any]]:
    role_rows = db.query(RolePermission).filter(RolePermission.role == user.role).all()
    overrides = {
        o.section: o
        for o in db.query(UserPermission).filter(UserPermission.user_id == user.id).all()
    }
    result: dict[str, dict[str, Any]] = {}
    for row in role_rows:
        base = {
            "can_access": row.can_access,
            "can_create": row.can_create,
            "can_update": row.can_update,
            "can_delete": row.can_delete,
            "visible_columns": list(row.visible_columns or []),
            "visible_fields": list(row.visible_fields or []),
            "required_fields": list(row.required_fields or []),
        }
        result[row.section] = _merge_override(base, overrides.get(row.section))
    # ensure all sections present
    for section in Section:
        if section.value not in result:
            result[section.value] = _default_rule(Role(user.role), section)
    return result


def require_section_access(perms: dict, section: Section, action: str = "access") -> None:
    rule = perms.get(section.value, {})
    key = {
        "access": "can_access",
        "create": "can_create",
        "update": "can_update",
        "delete": "can_delete",
    }.get(action, "can_access")
    if action == "access":
        ok = rule.get("can_access", False)
    else:
        ok = rule.get("can_access", False) and rule.get(key, False)
    if not ok:
        raise HTTPException(status_code=403, detail=f"Недостаточно прав: {section.value}/{action}")


def get_section_rule(perms: dict, section: Section) -> dict[str, Any]:
    return perms.get(section.value, {})