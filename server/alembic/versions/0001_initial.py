"""empty initial revision placeholder — use create_all for MVP."""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Tables are created via SQLAlchemy metadata.create_all in server startup.
    pass


def downgrade() -> None:
    pass