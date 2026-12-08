"""Add durable App video assessment envelopes. Existing clinical rows unchanged."""
from alembic import op
import sqlalchemy as sa
revision='v7d9f1a3b5c7'
down_revision='u6c8e0f2a4b6'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('mobile_video_assessments',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('patient_id',sa.String(36),sa.ForeignKey('patients.id'),nullable=False),
        sa.Column('operator_id',sa.String(36),sa.ForeignKey('staff_users.id'),nullable=False),
        *[sa.Column(k,sa.String(n),nullable=False) for k,n in [('device_id',100),('local_profile_id',100),('request_id',100),('module',32),('payload_sha256',64),('status',32)]],
        sa.Column('parameters_json',sa.Text(),nullable=False),
        sa.Column('stored_path',sa.String(512),nullable=True),
        sa.Column('session_id',sa.String(36),nullable=True),
        sa.Column('result_json',sa.Text(),nullable=True),
        sa.Column('error_code',sa.String(80),nullable=True),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False),
        sa.UniqueConstraint('device_id','request_id',name='uq_mobile_video_request'))
    op.create_index('ix_mobile_video_assessments_patient_id','mobile_video_assessments',['patient_id'])
    if op.get_context().dialect.name in ('sqlite','postgresql'):
        op.create_index('uq_mobile_video_active_patient','mobile_video_assessments',['patient_id'],unique=True,sqlite_where=sa.text("status IN ('PENDING','RUNNING')"),postgresql_where=sa.text("status IN ('PENDING','RUNNING')"))
    op.create_index('ix_mobile_video_assessments_status','mobile_video_assessments',['status'])

def downgrade():
    if op.get_bind().execute(sa.text('SELECT COUNT(*) FROM mobile_video_assessments')).scalar():
        raise RuntimeError('Retain uploaded clinical history. Use a reviewed forward migration instead of destructive downgrade.')
    op.drop_table('mobile_video_assessments')
