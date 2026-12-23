"""restrict audit log

Revision ID: 2e350d41b994
Revises: 1fcbe4189a83
Create Date: 2026-12-23 09:55:11.803421

"""
from typing import Sequence, Union

from alembic import op


revision: str = '2e350d41b994'
down_revision: Union[str, Sequence[str], None] = '1fcbe4189a83'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
          IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'graintrail_app') THEN
            REVOKE UPDATE, DELETE ON audit_logs FROM graintrail_app;
          END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    pass