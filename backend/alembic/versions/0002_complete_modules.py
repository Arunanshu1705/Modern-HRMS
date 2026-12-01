"""Announcement categories, project status, CV summary, saved reports; chats belong to users.

Revision ID: 0002
Revises: 0001
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

category = sa.Enum("COMPANY", "HR", "EVENTS", "IMPORTANT", name="announcementcategory")
NAMING = {"fk": "%(table_name)s_%(column_0_name)s_fkey"}
CHAT_TABLES = ("chat_sessions", "chat_messages")


def _move_chat_fk(old: str, new: str, convert: str, orphans: dict) -> None:
    for table in CHAT_TABLES:
        with op.batch_alter_table(table, naming_convention=NAMING) as batch:
            batch.drop_constraint(f"{table}_user_id_fkey", type_="foreignkey")
    # Messages first: they reference sessions.
    for table in reversed(CHAT_TABLES):
        op.execute(orphans[table])
    for table in CHAT_TABLES:
        op.execute(convert.format(table=table))
    for table in CHAT_TABLES:
        with op.batch_alter_table(table, naming_convention=NAMING) as batch:
            batch.create_foreign_key(f"{table}_user_id_fkey", new, ["user_id"], ["id"])


def upgrade() -> None:
    bind = op.get_bind()
    category.create(bind, checkfirst=True)
    with op.batch_alter_table("announcements") as batch:
        batch.add_column(sa.Column("category", category, server_default="COMPANY", nullable=False))
    with op.batch_alter_table("employees") as batch:
        batch.add_column(sa.Column("summary", sa.Text(), nullable=True))
        batch.add_column(sa.Column("prior_experience_years", sa.Float(), nullable=True))
    with op.batch_alter_table("projects") as batch:
        batch.add_column(sa.Column("status", sa.String(20), server_default="Planning", nullable=False))
        batch.add_column(sa.Column("progress", sa.Integer(), server_default="0", nullable=False))
    with op.batch_alter_table("attendance") as batch:
        batch.alter_column("check_in", existing_type=sa.Time(), nullable=True)

    # Chat rows pointed at employees.id; employees without a login cannot have chatted.
    no_login = "(SELECT id FROM employees WHERE user_id IS NULL)"
    _move_chat_fk(
        "employees", "users",
        "UPDATE {table} SET user_id = (SELECT e.user_id FROM employees e WHERE e.id = {table}.user_id)",
        {
            "chat_messages": f"DELETE FROM chat_messages WHERE user_id IN {no_login} OR session_id IN "
                             f"(SELECT id FROM chat_sessions WHERE user_id IN {no_login})",
            "chat_sessions": f"DELETE FROM chat_sessions WHERE user_id IN {no_login}",
        },
    )

    op.create_table(
        "saved_reports",
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("kind", sa.String(30), nullable=False),
        sa.Column("month", sa.Integer(), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_saved_reports_id", "saved_reports", ["id"])


def downgrade() -> None:
    op.drop_table("saved_reports")
    no_employee = "(SELECT u.id FROM users u WHERE u.id NOT IN (SELECT user_id FROM employees WHERE user_id IS NOT NULL))"
    _move_chat_fk(
        "users", "employees",
        "UPDATE {table} SET user_id = (SELECT e.id FROM employees e WHERE e.user_id = {table}.user_id)",
        {
            "chat_messages": f"DELETE FROM chat_messages WHERE user_id IN {no_employee}",
            "chat_sessions": f"DELETE FROM chat_sessions WHERE user_id IN {no_employee}",
        },
    )
    # The old schema cannot hold an absence without a time.
    op.execute("UPDATE attendance SET check_in = '00:00:00' WHERE check_in IS NULL")
    with op.batch_alter_table("attendance") as batch:
        batch.alter_column("check_in", existing_type=sa.Time(), nullable=False)
    with op.batch_alter_table("projects") as batch:
        batch.drop_column("progress")
        batch.drop_column("status")
    with op.batch_alter_table("employees") as batch:
        batch.drop_column("prior_experience_years")
        batch.drop_column("summary")
    with op.batch_alter_table("announcements") as batch:
        batch.drop_column("category")
    category.drop(op.get_bind(), checkfirst=True)
