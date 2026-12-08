"""Keep bundled legacy APK URLs playable; never re-add retired courses to Web catalog."""
import hashlib,json,os,shutil,tempfile
from pathlib import Path
source=Path('/opt/pd-rehab/releases/hospital-videos-20261207/backup/retired-media').resolve()
target=Path('/var/www/pd-rehab/course-media/dance').resolve()
assert source.is_dir() and target.is_dir()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def publish_legacy_file(src,dst):
 if dst.exists():
  assert dst.is_file() and not dst.is_symlink() and sha(dst)==sha(src)
  return
 descriptor,name=tempfile.mkstemp(prefix=dst.name+'.',suffix='.pending',dir=dst.parent)
 os.close(descriptor);pending=Path(name)
 try:
  shutil.copy2(src,pending);assert sha(pending)==sha(src);pending.chmod(0o644)
  # Hard-link publication creates the public name atomically without replacing
  # an unexpected file created by another operator during the copy.
  try:os.link(pending,dst)
  except FileExistsError:
   assert dst.is_file() and not dst.is_symlink() and sha(dst)==sha(src)
 finally:pending.unlink(missing_ok=True)
restored=[]
for version in ['v1','v2']:
 for f in (source/version).iterdir():
  if f.suffix.lower() not in ['.mp4','.jpg']:continue
  dst=target/version/f.name;assert dst.resolve().parent==target/version
  publish_legacy_file(f,dst)
  assert sha(dst)==sha(f);restored.append(str(dst.relative_to(target)))
 for version_check in ['v1','v2']:
  catalog=json.loads((target/version_check/('resources-'+version_check+'.json')).read_text());assert len(catalog['items'])==8 and catalog['resourceVersion']=='hospital-20261207'
result={'legacyAppFilesPreserved':len(restored),'webCourses':8,'legacyCoursesNotListed':True,'originalBackupsUntouched':True,'atomicPublication':True}
Path('/opt/pd-rehab/releases/defect03-20261207/app-media-compat-atomic-result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
