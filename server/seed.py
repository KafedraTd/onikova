from sqlalchemy.orm import Session

from server.auth import hash_password
from server.config import settings
from server.models import User, UserViewSettings
from server.permissions import seed_role_permissions
from shared.constants import Role


def seed_database(db: Session) -> None:
    seed_role_permissions(db)
    admin = db.query(User).filter(User.username == settings.default_admin_username).first()
    if not admin:
        admin = User(
            username=settings.default_admin_username,
            password_hash=hash_password(settings.default_admin_password),
            full_name=settings.default_admin_full_name,
            role=Role.DIRECTOR.value,
            contacts="",
            is_active=True,
        )
        db.add(admin)
        db.flush()
        db.add(UserViewSettings(user_id=admin.id, show_date_tree=True, hidden_columns={}))
        db.commit()
    elif not admin.view_settings:
        db.add(UserViewSettings(user_id=admin.id, show_date_tree=True, hidden_columns={}))
        db.commit()