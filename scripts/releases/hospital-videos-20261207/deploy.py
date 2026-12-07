"""Hospital media + static release; no database migration or service restart."""
import hashlib,json,os,shutil,subprocess,sys,tarfile
from pathlib import Path
stage=Path(sys.argv[1]).resolve();assert stage==Path('/opt/pd-rehab/releases/hospital-videos-20261207')
repo=Path('/opt/pd-rehab/app/PD-Rehab-Web');web=Path('/var/www/pd-rehab')
def cmd(*args):return subprocess.check_output(args,text=True).strip()
def git(*args):return cmd('git','-c','safe.directory='+str(repo),'-C',str(repo),*args)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def atomic(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True);tmp=dst.with_name(dst.name+'.hospital-pending');shutil.copyfile(src,tmp);tmp.chmod(0o644);os.replace(tmp,dst)
def extract(src,dst):
 dst.mkdir(mode=0o700)
 with tarfile.open(src) as a:
  assert all(not m.issym() and not m.islnk() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts for m in a.getmembers());a.extractall(dst,filter='data')
m=json.loads((stage/'manifest.json').read_text());assert git('rev-parse','HEAD')==m['old'] and not git('status','--porcelain')
for f,h in m['files'].items():assert sha(stage/f)==h
units=['pd-rehab-backend','nginx','exercises','his-18092-tls','llm-api-platform','smoking-monitor-api','smoking-monitoring-system-api']
states={u:cmd('systemctl','show',u,'-p','MainPID','-p','ActiveState') for u in units}
apk=web/'app-releases/0.1.73-75/qinban-0.1.73-android-universal.apk';apksha=sha(apk)
extract(stage/'frontend.tar.gz',stage/'builds');extract(stage/'media.tar',stage/'media')
media=web/'course-media/dance/hospital-20261207';assert not media.exists();shutil.copytree(stage/'media',media);os.chmod(media,0o755)
for f in media.iterdir():f.chmod(0o644)
backup=stage/'backup';backup.mkdir(mode=0o700)
for d in ['dist','dist-under-path']:shutil.copy2(web/d/'index.html',backup/(d+'.html'))
(backup/'state.json').write_text(json.dumps({'old':m['old'],'new':m['new'],'services':states}))
git('fetch',str(stage/'release.bundle'),'HEAD');assert git('rev-parse','FETCH_HEAD')==m['new'];git('merge','--ff-only',m['new'])
try:
 for kind,d in [('root','dist'),('under','dist-under-path')]:
  source=stage/'builds'/kind
  for f in source.rglob('*'):
   if not f.is_file() or f==source/'index.html':continue
   rel=f.relative_to(source)
   assert rel.parts[:2] not in [('assets','app-releases'),('assets','dance')]
   dst=web/d/rel;assert dst.resolve().is_relative_to(web.resolve()) and not dst.is_symlink()
   if dst.is_file() and sha(dst)==sha(f):continue
   if dst.exists():
    save=backup/'static'/d/rel;save.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dst,save)
   atomic(f,dst)
  atomic(source/'index.html',web/d/'index.html')
 assert all(cmd('systemctl','show',u,'-p','MainPID','-p','ActiveState')==s for u,s in states.items());assert sha(apk)==apksha
 result={'commit':m['new'],'videos':8,'servicesUnchanged':True,'apkUnchanged':True,'migration':False,'backup':str(backup)}
 (stage/'deployment-result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
except BaseException:
 for d in ['dist','dist-under-path']:atomic(backup/(d+'.html'),web/d/'index.html')
 for f in (backup/'static').rglob('*'):
  if f.is_file():atomic(f,web/f.relative_to(backup/'static'))
 assert not git('status','--porcelain');git('switch','--detach',m['old']);raise
