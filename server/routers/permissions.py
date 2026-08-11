from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from server.auth import get_current_user, get_user_perms, require_director
from server.database import get_db
from server.models import RolePermission, User, UserPermission, UserViewSettings
from server.permissions import effective_permissions
from shared.constants import Role, Section
from shared.schemas import (
    RolePermissionOut,
    RolePermissionUpdate,
    UserPermissionOut,
    UserPermissionUpsert,
    ViewSettingsOut,
    ViewSettingsUpdate,
)

router = APIRouter(prefix="/api/permissions", tags=["permissions"])


@router.get("/effective")
def get_effective(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return effective_permissions(db, user)


@router.get("/roles", response_model=list[RolePermissionOut])
def list_role_permissions(_admin: User = Depends(require_director), db: Session = Depends(get_db)):
    return db.query(RolePermission).order_by(RolePermission.role, RolePermission.section).all()


@router.put("/roles/{role}/{section}", response_model=RolePermissionOut)
def update_role_permission(
    role: Role,
    section: Section,
    payload: RolePermissionUpdate,
    _admin: User = Depends(require_director),
    db: Session = Depends(get_db),
):
    row = (
        db.query(RolePermission)
        .filter(RolePermission.role == role.value, RolePermission.section == section.value)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Правило не найдено")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


@router.get("/users/{user_id}", response_model=list[UserPermissionOut])
def list_user_overrides(
    user_id: int, _admin: User = Depends(require_director), db: Session = Depends(get_db)
):
    return db.query(UserPermission).filter(UserPermission.user_id == user_id).all()


@router.put("/users/{user_id}", response_model=UserPermissionOut)
def upsert_user_override(
    user_id: int,
    payload: UserPermissionUpsert,
    _admin: User = Depends(require_director),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    row = (
        db.query(UserPermission)
        .filter(UserPermission.user_id == user_id, UserPermission.section == payload.section.value)
        .first()
    )
    data = payload.model_dump(exclude_unset=True)
    section = data.pop("section")
    if isinstance(section, Section):
        section = section.value
    if not row:
        row = UserPermission(user_id=user_id, section=section)
        db.add(row)
    for key, value in data.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/users/{user_id}/{section}")
def delete_user_override(
    user_id: int,
    section: Section,
    _admin: User = Depends(require_director),
    db: Session = Depends(get_db),
):
    row = (
        db.query(UserPermission)
        .filter(UserPermission.user_id == user_id, UserPermission.section == section.value)
        .first()
    )
    if row:
        db.delete(row)
        db.commit()
    return {"ok": True}


@router.get("/view", response_model=ViewSettingsOut)
def get_view_settings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    vs = db.query(UserViewSettings).filter(UserViewSettings.user_id == user.id).first()
    if not vs:
        vs = UserViewSettings(user_id=user.id, show_date_tree=True, hidden_columns={})
        db.add(vs)
        db.commit()
        db.refresh(vs)
    return ViewSettingsOut(
        show_date_tree=vs.show_date_tree,
        hidden_columns=vs.hidden_columns or {},
        my_base_card_view=bool(getattr(vs, "my_base_card_view", False)),
        bento_ui=bool(getattr(vs, "bento_ui", False)),
        bento_ui_ult=bool(getattr(vs, "bento_ui_ult", False)),
    )


@router.put("/view", response_model=ViewSettingsOut)
def update_view_settings(
    payload: ViewSettingsUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vs = db.query(UserViewSettings).filter(UserViewSettings.user_id == user.id).first()
    if not vs:
        vs = UserViewSettings(user_id=user.id, show_date_tree=True, hidden_columns={})
        db.add(vs)
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(vs, key, value)
    db.commit()
    db.refresh(vs)
    return ViewSettingsOut(
        show_date_tree=vs.show_date_tree,
        hidden_columns=vs.hidden_columns or {},
        my_base_card_view=bool(getattr(vs, "my_base_card_view", False)),
        bento_ui=bool(getattr(vs, "bento_ui", False)),
        bento_ui_ult=bool(getattr(vs, "bento_ui_ult", False)),
    )


@router.get("/check/{section}")
def check_section(
    section: Section,
    perms: dict = Depends(get_user_perms),
):
    return perms.get(section.value, {})