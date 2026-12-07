"""Static-only follow-up: assert backend unchanged, never migrate or restart."""
import hashlib,json,os,shutil,sqlite3,subprocess,sys,tarfile
from pathlib import Path
stage=Path(sys.argv[1]).resolve();assert stage==Path('/opt/pd-rehab/releases/defect03-20261207/static-final')
repo=Path('/opt/pd-rehab/app/PD-Rehab-Web');web=Path('/var/www/pd-rehab')
def cmd(*a):return subprocess.check_output(a,text=True).strip()
def git(*a):return cmd('git','-c','safe.directory='+str(repo),'-C',str(repo),*a)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def atomic(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True);tmp=dst.with_name(dst.name+'.static-final-pending');shutil.copyfile(src,tmp);tmp.chmod(0o644);os.replace(tmp,dst)
m=json.loads((stage/'manifest.json').read_text());assert git('rev-parse','HEAD')==m['old'] and not git('status','--porcelain')
for name,h in m['files'].items():assert sha(stage/name)==h
units=['pd-rehab-backend','nginx','exercises','his-18092-tls','llm-api-platform','smoking-monitor-api','smoking-monitoring-system-api']
states={u:cmd('systemctl','show',u,'-p','MainPID','-p','ActiveState') for u in units}
apk=web/'app-releases/0.1.73-75/qinban-0.1.73-android-universal.apk';apk_sha=sha(apk)
with sqlite3.connect('file:/opt/pd-rehab/data/pd.db?mode=ro',uri=True) as db:assert db.execute('select version_num from alembic_version').fetchone()[0]=='u6c8e0f2a4b6'
git('fetch',str(stage/'release.bundle'),'HEAD');assert git('rev-parse','FETCH_HEAD')==m['new'];assert not git('diff',m['old'],m['new'],'--','backend/app','backend/alembic')
builds=stage/'builds';builds.mkdir(mode=0o700)
with tarfile.open(stage/'frontend.tar.gz') as a:
 assert all(not x.issym() and not x.islnk() and not Path(x.name).is_absolute() and '..' not in Path(x.name).parts for x in a.getmembers());a.extractall(builds,filter='data')
backup=stage/'backup';backup.mkdir(mode=0o700)
for d in ['dist','dist-under-path']:shutil.copy2(web/d/'index.html',backup/(d+'.html'))
git('merge','--ff-only',m['new'])
try:
 for kind,d in [('root','dist'),('under','dist-under-path')]:
  source=builds/kind
  for f in source.rglob('*'):
   if not f.is_file() or f==source/'index.html':continue
   rel=f.relative_to(source);assert rel.parts[:2] not in [('assets','app-releases'),('assets','dance')]
   dst=web/d/rel;assert dst.resolve().is_relative_to(web.resolve()) and not dst.is_symlink()
   if dst.is_file() and sha(dst)==sha(f):continue
   if dst.exists():
    save=backup/'static'/d/rel;save.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dst,save)
   atomic(f,dst)
  atomic(source/'index.html',web/d/'index.html')
 assert states=={u:cmd('systemctl','show',u,'-p','MainPID','-p','ActiveState') for u in units};assert sha(apk)==apk_sha;assert not git('status','--porcelain')
 result={'commit':m['new'],'allServicesUnchanged':True,'apkUnchanged':True,'migration':False,'backup':str(backup)};(stage/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
except BaseException:
 for d in ['dist','dist-under-path']:atomic(backup/(d+'.html'),web/d/'index.html')
 for f in (backup/'static').rglob('*'):
  if f.is_file():atomic(f,web/f.relative_to(backup/'static'))
 if not git('status','--porcelain'):git('switch','--detach',m['old'])
 raise
