"""Add symptoms and retain each existing emergency contact in an ordered child table."""

from uuid import uuid4

from alembic import op
import sqlalchemy as sa

revision = "u6c8e0f2a4b6"
down_revision = "t5b7c9d1e3f5"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("patients", sa.Column("symptom_description", sa.Text(), nullable=True))
    contacts = op.create_table(
        "patient_emergency_contacts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("patient_id", sa.String(36), sa.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(128), nullable=True),
        sa.Column("relationship", sa.String(128), nullable=True),
        sa.Column("phone", sa.String(32), nullable=True),
    )
    op.create_index("ix_patient_emergency_contacts_patient_id", contacts.name, ["patient_id"])

    patients = sa.table(
        "patients",
        sa.column("id"),
        sa.column("emergency_contact"),
        sa.column("emergency_phone"),
    )
    connection = op.get_bind()
    legacy = connection.execute(
        sa.select(patients).where(
            sa.or_(patients.c.emergency_contact.is_not(None), patients.c.emergency_phone.is_not(None))
        )
    )
    for batch in legacy.partitions(500):
        connection.execute(contacts.insert(), [
            {"id": str(uuid4()), "patient_id": patient.id, "position": 0,
             "name": patient.emergency_contact, "relationship": None, "phone": patient.emergency_phone}
            for patient in batch
        ])


def downgrade():
    op.drop_table("patient_emergency_contacts")
    op.drop_column("patients", "symptom_description")
