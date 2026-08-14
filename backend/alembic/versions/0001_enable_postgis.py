"""enable postgis extension

Revision ID: 0001
Revises:
Create Date: 2026-08-14

Rulam CREATE EXTENSION explicit din migratie (nu ne bazam pe imaginea Docker),
ca sa functioneze identic si pe un Postgres gestionat (RDS, Neon, Supabase).
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')


def downgrade() -> None:
    # Nu stergem extensiile: alte scheme din aceeasi baza pot depinde de ele.
    pass
