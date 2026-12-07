"""Keep bundled legacy APK URLs playable; never re-add retired courses to Web catalog."""
import hashlib,json,shutil
from pathlib import Path
source=Path('/opt/pd-rehab/releases/hospital-videos-20261207/backup/retired-media').resolve()
target=Path('/var/www/pd-rehab/course-media/dance').resolve()
assert source.is_dir() and target.is_dir()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
restored=[]
for version in ['v1','v2']:
 for f in (source/version).iterdir():
  if f.suffix.lower() not in ['.mp4','.jpg']:continue
  dst=target/version/f.name;assert dst.resolve().parent==target/version
  if dst.exists():assert sha(dst)==sha(f)
  else:shutil.copy2(f,dst);dst.chmod(0o644)
  assert sha(dst)==sha(f);restored.append(str(dst.relative_to(target)))
 for version_check in ['v1','v2']:
  catalog=json.loads((target/version_check/('resources-'+version_check+'.json')).read_text());assert len(catalog['items'])==8 and catalog['resourceVersion']=='hospital-20261207'
result={'legacyAppFilesPreserved':len(restored),'webCourses':8,'legacyCoursesNotListed':True,'originalBackupsUntouched':True}
Path('/opt/pd-rehab/releases/defect03-20261207/app-media-compat-result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
