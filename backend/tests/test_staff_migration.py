"""Rehearse the additive migration on empty and populated isolated SQLite."""
import os
import sqlite3
import subprocess
import sys
from pathlib import Path


def test_staff_additive_migration_preserves_all_business_rows(tmp_path):
    backend=Path(__file__).resolve().parents[1]
    def migrate(path,version):
        _upgrade(backend, path, version)
    empty=tmp_path/'fresh.db';migrate(empty,'head')
    with sqlite3.connect(empty) as c:
        assert c.execute('SELECT version_num FROM alembic_version').fetchone()[0]=='u6c8e0f2a4b6'
        assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert c.execute('PRAGMA foreign_key_check').fetchall()==[]
    old=tmp_path/'old.db';migrate(old,'o1d3e5f7a9b1')
    with sqlite3.connect(old) as c:
        c.execute("INSERT INTO staff_users (id,username,password_hash,display_name,role,is_active,created_at,updated_at) VALUES ('old-admin','oldadmin','hashed-original','Admin','ADMIN',1,'2026-11-18','2026-11-18')")
        c.execute("INSERT INTO patients (id,hospital_number,name,sex,dominant_hand,affected_side,medication_state,is_deleted,created_at,updated_at) VALUES ('old-patient','P123','Original patient','UNKNOWN','UNKNOWN','UNKNOWN','UNKNOWN',0,'2026-11-18','2026-11-18')")
        c.execute("INSERT INTO assessment_sessions (id,patient_id,session_type,status,medication_state,created_by,created_at,updated_at) VALUES ('old-assessment','old-patient','COMPREHENSIVE','COMPLETED','UNKNOWN','old-admin','2026-11-18','2026-11-18')")
        c.commit()
        tables=[r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT IN ('alembic_version','sqlite_sequence')")]
        # Compare the legacy columns only: later additive migrations may add columns,
        # and those new columns must not be mistaken for lost business data.
        columns={t:[r[1] for r in c.execute(f'PRAGMA table_info("{t}")')] for t in tables}
        rows={t:c.execute(f'SELECT * FROM "{t}" ORDER BY rowid').fetchall() for t in tables}
    migrate(old,'head')
    with sqlite3.connect(old) as c:
        for table,before in rows.items():
            selected=','.join(f'"{column}"' for column in columns[table])
            assert c.execute(f'SELECT {selected} FROM "{table}" ORDER BY rowid').fetchall()==before,table
        # The new clinical fields stay unrecorded for historical rows and are never
        # backfilled or inferred from existing columns.
        assert c.execute("SELECT onset_side FROM patients WHERE id='old-patient'").fetchone()==('UNKNOWN',)
        assert c.execute(
            "SELECT medication_use_status FROM patients WHERE id='old-patient'"
        ).fetchone()==('UNKNOWN',)
        assert c.execute(
            "SELECT age_years, age_recorded_on FROM patients WHERE id='old-patient'"
        ).fetchone()==(None,None)
        assert c.execute('SELECT count(*) FROM staff_applications').fetchone()[0]==0
        assert c.execute('PRAGMA foreign_key_check').fetchall()==[]
        assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'


def _upgrade(backend, path, revision):
    env = {**os.environ, 'APP_ENV': 'test', 'DATABASE_URL': 'sqlite:///' + path.as_posix()}
    process = subprocess.run(
        [sys.executable, '-m', 'alembic', 'upgrade', revision], cwd=backend,
        env=env, capture_output=True, text=True, timeout=90,
    )
    assert process.returncode == 0, process.stderr


def test_defect03_preserves_legacy_emergency_contact_bytes_and_partial_rows(tmp_path):
    backend = Path(__file__).resolve().parents[1]
    path = tmp_path / 'legacy_profile.db'
    _upgrade(backend, path, 't5b7c9d1e3f5')
    legacy = [
        ('empty', None, None),
        ('name_only', '  联系人甲　', None),
        ('phone_only', None, '+00 (013) 01'),
        ('both', '联系人乙', '00123'),
        ('empty_strings', '', ''),
        ('deleted', None, '0033'),
    ]
    with sqlite3.connect(path) as db:
        db.executemany(
            """
            INSERT INTO patients (id,hospital_number,name,sex,dominant_hand,affected_side,
            medication_state,is_deleted,created_at,updated_at,emergency_contact,emergency_phone,
            age_years,age_recorded_on)
            VALUES (?,?,?,'OTHER','UNKNOWN','UNKNOWN','UNKNOWN',?,'2026-11-18','2026-11-19',?,?,0,'2020-02-29')
            """,
            [(key, key, key, key == 'deleted', name, phone) for key, name, phone in legacy],
        )
        original = db.execute("SELECT * FROM patients ORDER BY id").fetchall()
    _upgrade(backend, path, 'head')
    # Re-running Alembic at head cannot produce extra contact rows.
    _upgrade(backend, path, 'head')
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT * FROM patients ORDER BY id").fetchall() == [
            row + (None,) for row in original
        ]
        assert db.execute(
            "SELECT patient_id, name, phone, relationship, position "
            "FROM patient_emergency_contacts ORDER BY patient_id"
        ).fetchall() == sorted(
            (key, name, phone, None, 0) for key, name, phone in legacy
            if name is not None or phone is not None
        )
        assert db.execute("PRAGMA integrity_check").fetchone() == ('ok',)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
