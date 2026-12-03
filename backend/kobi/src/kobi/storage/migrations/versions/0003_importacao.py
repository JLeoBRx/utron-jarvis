"""Importação de conhecimento (AD-27): origem dos dados e procedência, conflitos e registros arquivados.

Revisão: 0003
Anterior: 0002
"""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

Stamp = sa.DateTime(timezone=True)
NOW = sa.func.current_timestamp()
WITH_ORIGIN = ("projects", "conversations", "memories")


def upgrade() -> None:
    for table in WITH_ORIGIN:
        op.add_column(table, sa.Column("origin", sa.String(16), nullable=False, server_default="kobi"))
    op.create_table("import_batches", sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("origin", sa.String(16), nullable=False),
                    sa.Column("source_path", sa.Text, nullable=False),
                    sa.Column("source_sha256", sa.String(64), nullable=False),
                    sa.Column("source_version", sa.String(32), nullable=False, server_default=""),
                    sa.Column("status", sa.String(16), nullable=False, server_default="applied"),
                    sa.Column("report", sa.JSON, nullable=False),
                    sa.Column("started_at", Stamp, nullable=False, server_default=NOW),
                    sa.Column("finished_at", Stamp),
                    sa.CheckConstraint("origin IN ('jarvis', 'safra')", name="ck_import_batches_origin"),
                    sa.CheckConstraint("status IN ('applied', 'failed')", name="ck_import_batches_status"))
    op.create_table("import_links", sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("batch_id", sa.Integer, sa.ForeignKey("import_batches.id", ondelete="CASCADE"),
                              nullable=False, index=True),
                    sa.Column("origin", sa.String(16), nullable=False),
                    sa.Column("source_table", sa.String(64), nullable=False),
                    sa.Column("source_id", sa.String(128), nullable=False),
                    sa.Column("target_table", sa.String(64), nullable=False),
                    sa.Column("target_id", sa.String(64), nullable=False),
                    sa.UniqueConstraint("origin", "source_table", "source_id"))
    op.create_table("import_conflicts", sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("batch_id", sa.Integer, sa.ForeignKey("import_batches.id", ondelete="CASCADE"),
                              nullable=False),
                    sa.Column("kind", sa.String(32), nullable=False),
                    sa.Column("key", sa.String(200), nullable=False),
                    sa.Column("current_value", sa.JSON),
                    sa.Column("incoming_value", sa.JSON),
                    sa.Column("origin", sa.String(16), nullable=False),
                    sa.Column("status", sa.String(16), nullable=False, server_default="open"),
                    sa.Column("resolution", sa.String(32), nullable=False, server_default=""),
                    sa.Column("created_at", Stamp, nullable=False, server_default=NOW),
                    sa.Column("resolved_at", Stamp),
                    sa.CheckConstraint("status IN ('open', 'resolved')", name="ck_import_conflicts_status"))
    op.create_index("ix_import_conflicts_status", "import_conflicts", ["status"])
    op.create_table("imported_records", sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("batch_id", sa.Integer, sa.ForeignKey("import_batches.id", ondelete="CASCADE"),
                              nullable=False),
                    sa.Column("origin", sa.String(16), nullable=False),
                    sa.Column("source_table", sa.String(64), nullable=False),
                    sa.Column("source_id", sa.String(128), nullable=False),
                    sa.Column("payload", sa.JSON, nullable=False),
                    sa.Column("created_at", Stamp, nullable=False, server_default=NOW))
    op.create_index("ix_imported_records_origin_source_table", "imported_records", ["origin", "source_table"])


def downgrade() -> None:
    op.drop_index("ix_imported_records_origin_source_table", table_name="imported_records")
    op.drop_table("imported_records")
    op.drop_index("ix_import_conflicts_status", table_name="import_conflicts")
    op.drop_table("import_conflicts")
    op.drop_table("import_links")
    op.drop_table("import_batches")
    for table in WITH_ORIGIN:
        with op.batch_alter_table(table) as batch:
            batch.drop_column("origin")
