"""Scoped static/APK release; no backend restart or database operation."""
import hashlib,json,os,shutil,subprocess,tarfile,urllib.request
from pathlib import Path
stage=Path('/opt/pd-rehab/releases/app-0.1.75-77-20261209-r1')
repo=Path('/opt/pd-rehab/app/PD-Rehab-Web'); web=Path('/var/www/pd-rehab')
def cmd(*a):return subprocess.check_output(a,text=True).strip()
def git(*a):return cmd('git','-c','safe.directory='+str(repo),'-C',str(repo),*a)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def states():return {u:cmd('systemctl','show',u,'-p','MainPID','-p','ActiveState') for u in ['pd-rehab-backend','nginx','exercises','his-18092-tls','llm-api-platform','smoking-monitor-api','smoking-monitoring-system-api','motion-atlas-341']}
def atomic(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True);tmp=dst.with_name(dst.name+'.release-075-tmp');shutil.copyfile(src,tmp);tmp.chmod(0o644);os.replace(tmp,dst)
m=json.loads((stage/'release.json').read_text()); assert git('rev-parse','HEAD')==m['old'] and not git('status','--porcelain')
for n,v in m['files'].items():assert sha(stage/n)==v,n
new=json.loads((stage/'latest-android.json').read_text());assert new['versionCode']==77 and new['versionName']=='0.1.75'
apk=web/'app-releases/0.1.75-77/qinban-0.1.75-android-universal.apk'
assert not apk.exists(),'Never overwrite an existing APK release'
assert (stage/apk.name).stat().st_size==new['sizeBytes'] and sha(stage/apk.name)==new['sha256']
manifest=web/'app-releases/latest-android.json';assert not manifest.exists(),'Unexpected existing release pointer; review first'
oldapk=web/'app-releases/0.1.74-76/qinban-0.1.74-android-universal.apk';oldsha=sha(oldapk)
conf=Path('/etc/nginx/snippets/pd-rehab-locations.conf');oldconf=conf.read_text()
needle='location /pd-rehab/assets/ {';assert oldconf.count(needle)==1
block='''# Mutable APK update pointer: do not inherit immutable asset caching.
location = /pd-rehab/assets/app-releases/latest-android.json {
    alias /var/www/pd-rehab/app-releases/latest-android.json;
    default_type application/json;
    add_header Cache-Control "no-cache, must-revalidate";
    etag on;
}

'''
assert 'location = /pd-rehab/assets/app-releases/latest-android.json' not in oldconf
protected=[p for p in Path('/opt/pd-rehab/config').iterdir() if p.is_file()]+[Path('/etc/nginx/conf.d/pd-rehab.conf')]
protected_sha={str(p):sha(p) for p in protected};before=states()
backup=stage/'backup';backup.mkdir(mode=0o700);shutil.copy2(conf,backup/'pd-rehab-locations.conf')
for d in ('dist','dist-under-path'):shutil.copy2(web/d/'index.html',backup/(d+'.html'))
(backup/'state.json').write_text(json.dumps({'services':before,'old':m['old'],'protected':protected_sha},indent=2))
builds=stage/'builds';builds.mkdir(mode=0o700)
with tarfile.open(stage/'frontend.tar.gz') as tar:
 assert all(not x.issym() and not x.islnk() and not Path(x.name).is_absolute() and '..' not in Path(x.name).parts for x in tar.getmembers())
 tar.extractall(builds,filter='data')
git('fetch',str(stage/'release.bundle'),'HEAD');assert git('rev-parse','FETCH_HEAD')==m['new']
changed=False;confchanged=False
try:
 atomic(stage/apk.name,apk);assert sha(apk)==new['sha256']
 confcandidate=stage/'nginx-candidate.conf';confcandidate.write_text(oldconf.replace(needle,block+needle))
 atomic(confcandidate,conf);confchanged=True
 cmd('nginx','-t')
 git('merge','--ff-only',m['new']);changed=True
 for kind,d in [('root','dist'),('under','dist-under-path')]:
  source=builds/kind
  for f in source.rglob('*'):
   if not f.is_file() or f==source/'index.html':continue
   rel=f.relative_to(source);assert rel.parts[:2] not in [('assets','dance'),('assets','app-releases')]
   dest=web/d/rel;assert dest.resolve().is_relative_to(web.resolve()) and not dest.is_symlink()
   if dest.exists() and sha(dest)==sha(f):continue
   if dest.exists():
    save=backup/'static'/d/rel;save.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dest,save)
   atomic(f,dest)
  atomic(source/'index.html',web/d/'index.html')
 cmd('systemctl','reload','nginx')
 atomic(stage/'latest-android.json',manifest)
 with urllib.request.urlopen('http://127.0.0.1:18086/api/system/health',timeout=10) as r:assert json.load(r)['status']=='ok'
 assert states()==before and sha(oldapk)==oldsha
 assert {str(p):sha(p) for p in protected}==protected_sha
 assert not git('status','--porcelain')
 result={'commit':m['new'],'version':'0.1.75+77','apk_sha256':sha(apk),'apk_bytes':apk.stat().st_size,'old_apk_preserved':True,'all_service_states_and_pids_unchanged':True,'backend_restart':False,'database_migration':False,'nginx_target_only_cache_rule':True,'backup':str(backup)}
 (stage/'deployment-result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
except BaseException:
 if manifest.exists():manifest.unlink()
 for d in ('dist','dist-under-path'):atomic(backup/(d+'.html'),web/d/'index.html')
 for f in (backup/'static').rglob('*'):
  if f.is_file():atomic(f,web/f.relative_to(backup/'static'))
 if confchanged:
  atomic(backup/'pd-rehab-locations.conf',conf);cmd('nginx','-t');cmd('systemctl','reload','nginx')
 if changed and not git('status','--porcelain'):git('switch','--detach',m['old'])
 raise
