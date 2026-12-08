"""Rehearse upgrades only on disposable databases, preserving old table rows."""
import json,os,sqlite3,subprocess,sys
from pathlib import Path
repo=Path(__file__).resolve().parents[1]
root=repo/'.superpowers/sdd/plan'/('migration-rehearsal-'+__import__('datetime').datetime.now().strftime('%Y%m%d%H%M%S'))
root.mkdir(parents=True,exist_ok=False)

def command(db,*args):
    env={**os.environ,'APP_ENV':'test','DATABASE_URL':'sqlite:///'+db.as_posix(),
        'JWT_SECRET':'isolated-migration-test-only','BOOTSTRAP_ADMIN_PASSWORD':'isolated-test-only'}
    result=subprocess.run([sys.executable,*args],cwd=repo/'backend',env=env,text=True,encoding='utf-8',capture_output=True)
    with (root/'commands.log').open('a',encoding='utf-8') as log:log.write(result.stdout+result.stderr)
    if result.returncode:raise RuntimeError('Migration rehearsal failed; inspect local log')

def snapshot(db):
    with sqlite3.connect(db) as conn:
        return {name:conn.execute('SELECT * FROM "'+name+'" ORDER BY rowid').fetchall() for name, in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT IN ('alembic_version','sqlite_sequence') ORDER BY name")}
old=root/'existing.db'
command(old,'-m','alembic','upgrade','u6c8e0f2a4b6')
command(old,'-c',"from app.db.session import SessionLocal;from app.db.models import Patient; db=SessionLocal();db.add(Patient(hospital_number='PTEST-MIGRATION',name='Migration Test',sex='UNKNOWN',symptom_description='Preserve this value',emergency_contact='Test contact',emergency_phone='001-123'));db.commit();db.close()")
before=snapshot(old)
command(old,'-m','alembic','upgrade','head')
after=snapshot(old)
assert all(after[name]==values for name,values in before.items())
new=root/'fresh.db';command(new,'-m','alembic','upgrade','head')
results={}
for key,path in [('existing',old),('fresh',new)]:
    with sqlite3.connect(path) as db:
        assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok'
        assert db.execute('PRAGMA foreign_key_check').fetchall()==[]
        results[key]={'revision':db.execute('SELECT version_num FROM alembic_version').fetchone()[0],'integrity':'ok','foreign_key_violations':0}
results['old_tables_preserved']=len(before)
(root/'result.json').write_text(json.dumps(results,indent=2))
print(json.dumps(results))
