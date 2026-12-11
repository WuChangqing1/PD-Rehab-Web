"""Scoped unified follow-up release. No schema changes or database restoration."""
import hashlib,json,os,shutil,sqlite3,subprocess,tarfile,time,urllib.request
from pathlib import Path
stage=Path('/opt/pd-rehab/releases/unified-followup-20261211-r1');repo=Path('/opt/pd-rehab/app/PD-Rehab-Web');web=Path('/var/www/pd-rehab');database=Path('/opt/pd-rehab/data/pd.db')
def cmd(*a):return subprocess.check_output(a,text=True).strip()
def git(*a):return cmd('git','-c','safe.directory='+str(repo),'-C',str(repo),*a)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def states():return {u:cmd('systemctl','show',u,'-p','MainPID','-p','ActiveState') for u in ['nginx','exercises','his-18092-tls','llm-api-platform','smoking-monitor-api','smoking-monitoring-system-api','motion-atlas-341']}
def get(path):
 with urllib.request.urlopen('http://127.0.0.1:18086/api/'+path,timeout=10) as r:return json.load(r)
def ready(models):
 until=time.monotonic()+120
 while time.monotonic()<until:
  try:
   rows=get('system/models')['summary']['models']
   if get('system/health')['status']=='ok' and all(any(r['name']==n and r['version']==v and r['is_ready'] for r in rows) for n,v in models.items()):return
  except Exception:pass
  time.sleep(2)
 raise RuntimeError('Readiness timeout')
def extract(name,dest):
 dest.mkdir(mode=0o700)
 with tarfile.open(stage/name) as tar:
  assert all(not m.issym() and not m.islnk() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts for m in tar.getmembers());tar.extractall(dest,filter='data')
def atomic(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True);tmp=dst.with_name(dst.name+'.unified-release-tmp');shutil.copyfile(src,tmp);tmp.chmod(0o644);os.replace(tmp,dst)
m=json.loads((stage/'release.json').read_text());assert git('rev-parse','HEAD')==m['old'] and not git('status','--porcelain')
for n,v in m['files'].items():assert sha(stage/n)==v
before=states();models={r['name']:r['version'] for r in get('system/models')['summary']['models'] if r['is_ready']};assert len(models)==4
pid=cmd('systemctl','show','pd-rehab-backend','-p','MainPID','--value');args=Path('/proc/'+pid+'/cmdline').read_bytes().split(b'\0');assert args[args.index(b'--workers')+1]==b'1'
env=dict(x.decode().split('=',1) for x in Path('/proc/'+pid+'/environ').read_bytes().split(b'\0') if b'=' in x);assert Path(env['DATABASE_URL'].replace('sqlite:///','')).resolve()==database
protected=[Path('/etc/nginx/conf.d/pd-rehab.conf'),Path('/etc/nginx/snippets/pd-rehab-locations.conf'),web/'app-releases/latest-android.json',web/'app-releases/0.1.75-77/qinban-0.1.75-android-universal.apk']+[p for p in Path('/opt/pd-rehab/config').iterdir() if p.is_file()];protected_sha={str(p):sha(p) for p in protected}
with sqlite3.connect('file:'+str(database)+'?mode=ro',uri=True) as db:
 assert db.execute('select version_num from alembic_version').fetchone()[0]=='v7d9f1a3b5c7'
 for table,states_in in [('mobile_face_jobs',"'RUNNING','UPLOADING'"),('mobile_video_assessments',"'RUNNING'"),('face_recordings',"'UPLOADING','PROCESSING'")]:
  assert db.execute('select count(*) from '+table+' where status in ('+states_in+')').fetchone()[0]==0,'Active upload/inference; defer deployment'
git('fetch',str(stage/'release.bundle'),'HEAD');assert git('rev-parse','FETCH_HEAD')==m['new']
extract('backend.tar.gz',stage/'candidate');extract('frontend.tar.gz',stage/'builds')
qa=stage/'qa';qa.mkdir(mode=0o700)
qa_env={**env,'APP_ENV':'test','DATABASE_URL':'sqlite:///'+str(qa/'isolated.db'),'PYTHONPATH':str(stage/'candidate/backend'),'UPLOAD_DIR':str(qa/'uploads'),'OUTPUT_DIR':str(qa/'outputs'),'REPORT_DIR':str(qa/'reports')}
with (stage/'qa-smoke.log').open('w') as out:
 subprocess.run(['/opt/pd-rehab/venv/bin/python',str(stage/'candidate/scripts/releases/unified-followup-20261211/smoke.py')],cwd=stage/'candidate/backend',env=qa_env,stdout=out,stderr=subprocess.STDOUT,check=True)
assert 'ISOLATED_UNIFIED_SMOKE_OK' in (stage/'qa-smoke.log').read_text()
backup=stage/'backup';backup.mkdir(mode=0o700)
fd=os.open(backup/'pd.sqlite',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
with sqlite3.connect('file:'+str(database)+'?mode=ro',uri=True) as a,sqlite3.connect(backup/'pd.sqlite') as b:a.backup(b)
for d in ('dist','dist-under-path'):shutil.copy2(web/d/'index.html',backup/(d+'.html'))
(backup/'state.json').write_text(json.dumps({'old':m['old'],'new':m['new'],'models':models,'services':before,'protected_hashes':protected_sha},indent=2))
changed=False
try:
 subprocess.run(['systemctl','stop','pd-rehab-backend'],check=True);git('merge','--ff-only',m['new']);changed=True
 subprocess.run(['systemctl','start','pd-rehab-backend'],check=True);ready(models)
 for kind,d in [('root','dist'),('under','dist-under-path')]:
  source=stage/'builds'/kind
  for f in source.rglob('*'):
   if not f.is_file() or f==source/'index.html':continue
   rel=f.relative_to(source);assert rel.parts[:2] not in [('assets','dance'),('assets','app-releases')]
   dest=web/d/rel;assert dest.resolve().is_relative_to(web.resolve()) and not dest.is_symlink()
   if dest.exists() and sha(dest)==sha(f):continue
   if dest.exists():
    save=backup/'static'/d/rel;save.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dest,save)
   atomic(f,dest)
  atomic(source/'index.html',web/d/'index.html')
 assert states()==before and {str(p):sha(p) for p in protected}==protected_sha
 with sqlite3.connect('file:'+str(database)+'?mode=ro',uri=True) as db:assert db.execute('select version_num from alembic_version').fetchone()[0]=='v7d9f1a3b5c7'
 assert not git('status','--porcelain')
 result={'commit':m['new'],'candidate_smoke':True,'models_ready':4,'database_migration':False,'database_head':'v7d9f1a3b5c7','other_service_states_and_pids_unchanged':True,'proxy_providers_apk_update_manifest_unchanged':True,'backup':str(backup)}
 (stage/'deployment-result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
except BaseException:
 try:
  subprocess.run(['systemctl','stop','pd-rehab-backend'],check=True)
  for d in ('dist','dist-under-path'):atomic(backup/(d+'.html'),web/d/'index.html')
  for f in (backup/'static').rglob('*'):
   if f.is_file():atomic(f,web/f.relative_to(backup/'static'))
  if changed and not git('status','--porcelain'):git('switch','--detach',m['old'])
 finally:
  subprocess.run(['systemctl','start','pd-rehab-backend'],check=True);ready(models)
 raise
