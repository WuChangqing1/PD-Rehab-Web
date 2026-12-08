"""Additive cross-client metric release. Run only after local acceptance; never downgrade data."""
import hashlib,json,os,shutil,sqlite3,subprocess,sys,tarfile,time,urllib.request
from pathlib import Path
stage=Path(sys.argv[1]).resolve();assert stage==Path('/opt/pd-rehab/releases/metric-alignment-20261209-r1')
repo=Path('/opt/pd-rehab/app/PD-Rehab-Web');web=Path('/var/www/pd-rehab');database=Path('/opt/pd-rehab/data/pd.db')
units=['nginx','exercises','his-18092-tls','llm-api-platform','smoking-monitor-api','smoking-monitoring-system-api','motion-atlas-341']
def cmd(*a):return subprocess.check_output(a,text=True).strip()
def run(*a,**kw):return subprocess.run(a,check=True,**kw)
def git(*a):return cmd('git','-c','safe.directory='+str(repo),'-C',str(repo),*a)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def states():return {u:cmd('systemctl','show',u,'-p','MainPID','-p','ActiveState') for u in units}
def get(path):
 with urllib.request.urlopen('http://127.0.0.1:18086/api/'+path,timeout=10) as r:return json.load(r)
def ready(models):
 until=time.monotonic()+120
 while time.monotonic()<until:
  try:
   rows=get('system/models')['summary']['models']
   if get('system/health')['status']=='ok' and all(any(x['name']==n and x['version']==v and x['is_ready'] for x in rows) for n,v in models.items()):return
  except Exception:pass
  time.sleep(2)
 raise RuntimeError('Target readiness timeout')
def extract(src,dst):
 dst.mkdir(mode=0o700)
 with tarfile.open(src) as a:
  assert all(not m.issym() and not m.islnk() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts for m in a.getmembers());a.extractall(dst,filter='data')
def backup_db(dest):
 fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
 with sqlite3.connect('file:'+str(database)+'?mode=ro',uri=True) as src,sqlite3.connect(dest) as dst:src.backup(dst)
def snapshot(path,prior=None):
 result={}
 with sqlite3.connect('file:'+str(path)+'?mode=ro',uri=True) as db:
  tables=[r[0] for r in db.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%' and name!='alembic_version' order by name")]
  if prior is not None:assert set(tables)==set(prior)|{'mobile_video_assessments'}
  for table in (prior if prior is not None else tables):
   quoted='"'+table.replace('"','""')+'"';info=db.execute('pragma table_info('+quoted+')').fetchall();columns=prior[table]['columns'] if prior is not None else [r[1] for r in info]
   digest=hashlib.sha256();count=0;projection=','.join('"'+c.replace('"','""')+'"' for c in columns)
   for row in db.execute('select '+projection+' from '+quoted+' order by rowid'):
    digest.update(json.dumps(row,ensure_ascii=False,default=repr,separators=(',',':')).encode());digest.update(b'\n');count+=1
   result[table]={'columns':columns,'schema':[r for r in info if r[1] in columns],'rows':count,'digest':digest.hexdigest(),'foreignKeys':db.execute('pragma foreign_key_list('+quoted+')').fetchall(),'indexes':db.execute("select name,sql from sqlite_master where type='index' and tbl_name=? order by name",(table,)).fetchall()}
 return result
def verify(path,before):
 assert snapshot(path,before)==before,'Existing schema or rows changed'
 with sqlite3.connect('file:'+str(path)+'?mode=ro',uri=True) as db:
  assert db.execute('select version_num from alembic_version').fetchone()[0]=='v7d9f1a3b5c7'
  assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
  assert not db.execute('pragma foreign_key_check').fetchall()
  indexes=db.execute('pragma index_list(mobile_video_assessments)').fetchall()
  assert any(row[1]=='uq_mobile_video_active_patient' and row[2]==1 and row[4]==1 for row in indexes)
 return {'originalTablesPreserved':len(before),'oldSchemaAndRowsPreserved':True,'integrity':'ok','head':'v7d9f1a3b5c7'}

def migrate(root,url,env,log):
 with log.open('w') as out:run('/opt/pd-rehab/venv/bin/python','-m','alembic','upgrade','head',cwd=root/'backend',env={**env,'DATABASE_URL':url,'PYTHONPATH':str(root/'backend')},stdout=out,stderr=subprocess.STDOUT)
def atomic(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True);tmp=dst.with_name(dst.name+'.metric-alignment-pending');shutil.copyfile(src,tmp);tmp.chmod(0o644);os.replace(tmp,dst)
m=json.loads((stage/'manifest.json').read_text());old=m['old'];new=m['new'];assert git('rev-parse','HEAD')==old and not git('status','--porcelain')
for name,value in m['files'].items():assert sha(stage/name)==value
before_services=states();models={r['name']:r['version'] for r in get('system/models')['summary']['models'] if r['is_ready']};assert len(models)==4
pid=cmd('systemctl','show','pd-rehab-backend','-p','MainPID','--value');args=Path('/proc/'+pid+'/cmdline').read_bytes().split(b'\0');assert args[args.index(b'--workers')+1]==b'1'
env=dict(x.decode().split('=',1) for x in Path('/proc/'+pid+'/environ').read_bytes().split(b'\0') if b'=' in x);assert Path(env['DATABASE_URL'].replace('sqlite:///','')).resolve()==database
protected=[Path('/etc/nginx/conf.d/pd-rehab.conf'),Path('/etc/nginx/snippets/pd-rehab-locations.conf')]+[p for p in Path('/opt/pd-rehab/config').iterdir() if p.is_file()];protected_sha={str(p):sha(p) for p in protected}
apk=web/'app-releases/0.1.73-75/qinban-0.1.73-android-universal.apk';apk_sha=sha(apk)
git('fetch',str(stage/'release.bundle'),'HEAD');assert git('rev-parse','FETCH_HEAD')==new
extract(stage/'backend.tar.gz',stage/'candidate');extract(stage/'frontend.tar.gz',stage/'builds')
with sqlite3.connect('file:'+str(database)+'?mode=ro',uri=True) as db:assert db.execute('select version_num from alembic_version').fetchone()[0]=='u6c8e0f2a4b6'
backup_db(stage/'rehearsal.sqlite');baseline=snapshot(stage/'rehearsal.sqlite');migrate(stage/'candidate','sqlite:///'+str(stage/'rehearsal.sqlite'),env,stage/'rehearsal.log');rehearsal=verify(stage/'rehearsal.sqlite',baseline);(stage/'rehearsal-result.json').write_text(json.dumps(rehearsal,indent=2))
# Run real models once on a NEW private test DB, never on the production copy.
qa=stage/'pipeline-qa';qa.mkdir(mode=0o700)
qa_env={**env,'APP_ENV':'test','DATABASE_URL':'sqlite:///'+str(qa/'pipeline-qa.db'),
 'UPLOAD_DIR':str(qa/'uploads'),'OUTPUT_DIR':str(qa/'outputs'),'REPORT_DIR':str(qa/'reports'),
 'MICRO_EXPRESSION_ENTRY':'','TRAINING_VIDEO_ENABLED':'false','PYTHONPATH':str(stage/'candidate/backend')}
paths=json.loads(subprocess.check_output(['/opt/pd-rehab/venv/bin/python','-c',"import json;from app.core.config import settings;print(json.dumps({'HAND_LANDMARKER_PATH':str(settings.mediapipe_model_path),'POSE_LANDMARKER_PATH':str(settings.pose_landmarker_model_path)}))"],cwd=repo/'backend',env=env,text=True))
qa_env.update(paths)
migrate(stage/'candidate',qa_env['DATABASE_URL'],qa_env,stage/'pipeline-qa-migration.log')
with (stage/'pipeline-qa.log').open('w') as out:
 run('/opt/pd-rehab/venv/bin/python',str(stage/'candidate/scripts/releases/metric-alignment-20261209/verify_server_pipeline.py'),str(stage/'candidate/backend/tests/fixtures/finger_tapping_sample.mp4'),str(stage/'pose-cropped.mp4'),cwd=stage/'candidate/backend',env=qa_env,stdout=out,stderr=subprocess.STDOUT)
assert 'PIPELINE_QA_RESULT ' in (stage/'pipeline-qa.log').read_text()
assert states()==before_services

backup=stage/'backup';backup.mkdir(mode=0o700)
for d in ['dist','dist-under-path']:shutil.copy2(web/d/'index.html',backup/(d+'.html'))
(backup/'state.json').write_text(json.dumps({'old':old,'new':new,'models':models,'services':before_services}))
changed=False
try:
 with sqlite3.connect('file:'+str(database)+'?mode=ro',uri=True) as db:
  assert db.execute("select count(*) from mobile_face_jobs where status in ('RUNNING','UPLOADING')").fetchone()[0]==0,'Active face job; defer release'
 run('systemctl','stop','pd-rehab-backend');backup_db(backup/'pd.sqlite');baseline=snapshot(database)
 git('merge','--ff-only',new);changed=True;migrate(repo,env['DATABASE_URL'],env,stage/'production-migration.log');production=verify(database,baseline)
 run('systemctl','start','pd-rehab-backend');ready(models)
 new_apk=web/'app-releases/0.1.74-76/qinban-0.1.74-android-universal.apk'
 assert not new_apk.exists(),'Preserve existing release artifact'
 atomic(stage/'qinban-0.1.74-android-universal.apk',new_apk)
 assert sha(new_apk)==m['files']['qinban-0.1.74-android-universal.apk']
 for kind,d in [('root','dist'),('under','dist-under-path')]:
  source=stage/'builds'/kind
  for f in source.rglob('*'):
   if not f.is_file() or f==source/'index.html':continue
   rel=f.relative_to(source);assert rel.parts[:2] not in [('assets','app-releases'),('assets','dance')]
   dest=web/d/rel;assert dest.resolve().is_relative_to(web.resolve()) and not dest.is_symlink()
   if dest.is_file() and sha(dest)==sha(f):continue
   if dest.exists():
    copy=backup/'static'/d/rel;copy.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dest,copy)
   atomic(f,dest)
  atomic(source/'index.html',web/d/'index.html')
 assert states()==before_services;assert sha(apk)==apk_sha;assert {str(p):sha(p) for p in protected}==protected_sha;assert not git('status','--porcelain')
 result={'commit':new,'rehearsal':rehearsal,'productionMigration':production,'modelsReady':4,'otherServicesUnchanged':True,'proxyAndAsrConfigUnchanged':True,'oldApkUnchanged':True,'newApkVersion':'0.1.74+76','serverRealPipelineQa':True,'backup':str(backup)}
 (stage/'deployment-result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
except BaseException:
 # Recovery must never leave the target stopped because a Git check failed.
 recovery={'codeRestored':False,'staticRestored':False,'unknownWorktreePreserved':False}
 try:
  run('systemctl','stop','pd-rehab-backend')
  for d in ['dist','dist-under-path']:atomic(backup/(d+'.html'),web/d/'index.html')
  for f in (backup/'static').rglob('*'):
   if f.is_file():atomic(f,web/f.relative_to(backup/'static'))
  recovery['staticRestored']=True
  if changed:
   if git('status','--porcelain'):recovery['unknownWorktreePreserved']=True
   else:git('switch','--detach',old);recovery['codeRestored']=True
 finally:
  run('systemctl','start','pd-rehab-backend')
  (stage/'recovery-result.json').write_text(json.dumps(recovery,indent=2))
  ready(models)
 raise
