"""Execute the actual release try/except with IO stubs; never touch a server."""
import ast
import json
import shutil
from pathlib import Path
import pytest


def test_dirty_worktree_failure_restores_static_and_always_starts_service(tmp_path):
    source = Path(__file__).resolve().parents[2] / 'scripts/releases/defect03-20261207/deploy.py'
    tree = ast.parse(source.read_text(encoding='utf8'))
    release_try = next(node for node in reversed(tree.body) if isinstance(node, ast.Try))
    web = tmp_path / 'web'
    stage = tmp_path / 'stage'
    backup = stage / 'backup'
    backup.mkdir(parents=True)
    for kind, folder in [('root', 'dist'), ('under', 'dist-under-path')]:
        (web / folder).mkdir(parents=True)
        (stage / 'builds' / kind).mkdir(parents=True)
        (web / folder / 'index.html').write_text('old')
        (backup / (folder + '.html')).write_text('old')
        (stage / 'builds' / kind / 'index.html').write_text('new')
    for version in ['v1','v2']:
        destination=web/'course-media/dance'/version
        destination.mkdir(parents=True)
        (backup/('catalog-'+version+'.json')).write_text('old-catalog')
        (destination/('resources-'+version+'.json')).write_text('new-catalog')
    catalog = tmp_path/'repo/frontend/src/dance/resources-v2.json'
    catalog.parent.mkdir(parents=True)
    catalog.write_text('new-catalog')
    calls = []
    def atomic(src, dst):
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    def git(*args):
        if args[0] == 'status':
            return ' M unknown-user-file'
        if args[0] == 'switch':
            pytest.fail('Unknown changes must not be discarded by code rollback')
        return ''
    scope = dict(changed=False, run=lambda *a, **kw: calls.append(a),
        backup_db=lambda _: None, backup=backup, snapshot=lambda _: {}, database=tmp_path/'database',
        git=git,new='new',old='old',repo=tmp_path/'repo',migrate=lambda *a: None,
        env={'DATABASE_URL':'sqlite://'},stage=stage,verify=lambda *a: {},ready=lambda _: None,
        models={},web=web,sha=lambda _: 'unchanged',apk=tmp_path/'apk',apk_sha='unchanged',
        states=lambda: {},before_services={},protected=[],protected_sha={},atomic=atomic,json=json)
    with pytest.raises(AssertionError):
        exec(compile(ast.Module(body=[release_try],type_ignores=[]),str(source),'exec'),scope)
    assert calls[-1] == ('systemctl','start','pd-rehab-backend')
    for folder in ['dist','dist-under-path']:
        assert (web/folder/'index.html').read_text() == 'old'
    for version in ['v1','v2']:
        assert (web/'course-media/dance'/version/('resources-'+version+'.json')).read_text() == 'old-catalog'
    result=json.loads((stage/'recovery-result.json').read_text())
    assert result == {'codeRestored':False,'staticRestored':True,'unknownWorktreePreserved':True}


@pytest.mark.parametrize('failure', ['interrupted', 'bad-checksum'])
def test_legacy_media_publish_is_atomic_and_retryable(tmp_path, monkeypatch, failure):
    import os
    import tempfile
    source=Path(__file__).resolve().parents[2]/'scripts/releases/defect03-20261207/restore_app_media_compat.py'
    tree=ast.parse(source.read_text(encoding='utf8'))
    scope=dict(Path=Path,hashlib=__import__('hashlib'),os=os,tempfile=tempfile,shutil=shutil)
    functions=[node for node in tree.body if isinstance(node,ast.FunctionDef)]
    exec(compile(ast.Module(body=functions,type_ignores=[]),str(source),'exec'),scope)
    publish=scope['publish_legacy_file']
    src=tmp_path/'original.mp4';dst=tmp_path/'public.mp4';src.write_bytes(b'complete-video-data')
    copy=shutil.copy2
    def broken_copy(_src, pending):
        Path(pending).write_bytes(b'x')
        if failure=='interrupted':raise OSError('injected interruption')
    monkeypatch.setattr(shutil,'copy2',broken_copy)
    with pytest.raises((OSError,AssertionError)):
        publish(src,dst)
    assert not dst.exists()
    assert sorted(p.name for p in tmp_path.iterdir())==['original.mp4']
    monkeypatch.setattr(shutil,'copy2',copy)
    publish(src,dst)
    assert dst.read_bytes()==src.read_bytes()
    publish(src,dst)
    assert sorted(p.name for p in tmp_path.iterdir())==['original.mp4','public.mp4']


def test_legacy_media_publish_preserves_unexpected_existing_file(tmp_path):
    import os
    import tempfile
    source=Path(__file__).resolve().parents[2]/'scripts/releases/defect03-20261207/restore_app_media_compat.py'
    tree=ast.parse(source.read_text(encoding='utf8'))
    scope=dict(Path=Path,hashlib=__import__('hashlib'),os=os,tempfile=tempfile,shutil=shutil)
    exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)],type_ignores=[]),str(source),'exec'),scope)
    src=tmp_path/'original.mp4';dst=tmp_path/'public.mp4';src.write_bytes(b'new');dst.write_bytes(b'unknown-file')
    with pytest.raises(AssertionError):scope['publish_legacy_file'](src,dst)
    assert dst.read_bytes()==b'unknown-file'
