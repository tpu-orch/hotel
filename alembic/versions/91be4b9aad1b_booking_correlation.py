from alembic import op
import sqlalchemy as sa


revision = "91be4b9aad1b"
down_revision = "217f28339981"


def upgrade() -> None:
    op.alter_column("bookings", "compositeBookingId", existing_type=sa.Integer(), type_=sa.BigInteger())
    op.create_unique_constraint("uq_bookings_composite_id", "bookings", ["compositeBookingId"])


def downgrade() -> None:
    op.drop_constraint("uq_bookings_composite_id", "bookings", type_="unique")
    op.alter_column("bookings", "compositeBookingId", existing_type=sa.BigInteger(), type_=sa.Integer())
