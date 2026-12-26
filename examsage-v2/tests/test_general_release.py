"""Check the exact Windows and Mac downloads, not a developer installation."""
import hashlib
import json
import plistlib
import re
import stat
from pathlib import Path
from zipfile import ZipFile

import pytest

from test_macos_distribution import builder


VERSION = '3.1.5'
RELEASE = Path(__file__).resolve().parents[1] / 'releases' / ('v' + VERSION)
BUNDLE = 'ExamSage.app/Contents/'
KIT = BUNDLE + 'Resources/kit/'
PNG = 'src/examsage/web/studio/examsage.png'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def assert_manifest(archive, prefix=''):
    names = {n[len(prefix):] for n in archive.namelist() if n.startswith(prefix)}
    hashes = json.loads(archive.read(prefix + 'kit-files.json'))
    assert names == set(hashes) | {'kit-files.json'}
    for name, digest in hashes.items():
        assert sha(archive.read(prefix + name)) == digest, name


@pytest.mark.parametrize(('platform', 'suffix'), [('windows', 'Windows'), ('macos', 'macOS')])
def test_published_release_matches_rebuild(tmp_path, platform, suffix):
    name = f'ExamSage-Study-{suffix}.zip'
    rebuilt = tmp_path / name
    builder.build(rebuilt, platform=platform)
    published = RELEASE / name
    sums = (RELEASE / 'SHA256SUMS.txt').read_text('ascii').splitlines()
    assert sums.count(sha(published.read_bytes()) + '  ' + name) == 1
    with ZipFile(published) as actual, ZipFile(rebuilt) as built:
        assert len(set(actual.namelist())) == len(actual.infolist()) == len(built.infolist())
        assert actual.namelist() == built.namelist()
        assert_manifest(actual)
        for n in actual.namelist():
            assert all(p not in ('', '.', '..') for p in n.split('/'))
            assert ':' not in n and '\\' not in n
            assert actual.read(n) == built.read(n), n
            assert actual.getinfo(n).external_attr == built.getinfo(n).external_attr, n
            assert actual.getinfo(n).create_system == built.getinfo(n).create_system, n
            assert not n.lower().endswith(('.sqlite', '.sqlite3', '.db', '.pdf', '.pptx', '.log', '.jsonl'))
        prefix = KIT if platform == 'macos' else ''
        assert json.loads(actual.read(prefix + 'src/examsage/paper_topics.json')) == {}
        assert actual.read(prefix + PNG) == (RELEASE.parents[2]/'assets/examsage.png').read_bytes()
        if platform == 'windows':
            assert sha(actual.read('ExamSage.exe')) == '80544a411afc3fae4d36a3347e30295baddea2c09d3030489b978bee8a75700e'
            assert VERSION in actual.read('STUDENT-GUIDE.txt').decode()
        else:
            assert_manifest(actual, KIT)
            assert VERSION in actual.read('MAC-START-HERE.txt').decode()
            assert VERSION in actual.read('MAC-START-HERE-zh.txt').decode()


def test_ci_targets_latest_version_and_both_downloads():
    versions = [tuple(map(int, d.name[1:].split('.'))) for d in RELEASE.parent.iterdir()
                if d.is_dir() and re.fullmatch(r'v\d+\.\d+\.\d+', d.name)]
    assert max(versions) == tuple(map(int, VERSION.split('.')))
    assert sorted(p.name for p in RELEASE.glob('*.zip')) == [
        'ExamSage-Study-Windows.zip', 'ExamSage-Study-macOS.zip']
    assert len((RELEASE/'SHA256SUMS.txt').read_text('ascii').splitlines()) == 2
    for guide in ('README.md', 'README.en.md', 'examsage-v2/README.md'):
        doc = (RELEASE.parents[2]/guide).read_text('utf8')
        for os_name in ('Windows', 'macOS'):
            assert f'releases/v{VERSION}/ExamSage-Study-{os_name}.zip' in doc


def test_mac_finder_app_is_complete_and_matches_windows(tmp_path):
    zip_path = tmp_path / 'mac.zip'
    builder.build(zip_path, platform='macos')
    with ZipFile(zip_path) as mac, ZipFile(RELEASE/'ExamSage-Study-Windows.zip') as windows:
        info = plistlib.loads(mac.read(BUNDLE + 'Info.plist'))
        assert info['CFBundleShortVersionString'] == VERSION
        assert info['CFBundlePackageType'] == 'APPL'
        executable = BUNDLE + 'MacOS/' + info['CFBundleExecutable']
        assert stat.S_IMODE(mac.getinfo(executable).external_attr >> 16) == 0o755
        assert mac.read(executable).startswith(b'#!/bin/sh\n')
        assert b'\r' not in mac.read(executable)
        icns = mac.read(BUNDLE + 'Resources/' + info['CFBundleIconFile'])
        assert icns.startswith(b'icns') and int.from_bytes(icns[4:8], 'big') == len(icns)
        assert sha(icns) == '8b119426709bb2134af95765958863e39f7498f6a91732385edaff83f73e5f7c'
        for n in windows.namelist():
            if (n.startswith(('examples/', 'src/', 'plugin/')) or n == 'kit.py') and n != 'src/examsage/study_desktop.py':
                assert mac.read(KIT + n) == windows.read(n), n


def test_mac_optional_plugin_copy_is_relocatable_and_checks_integrity(tmp_path):
    import subprocess
    import sys

    original = tmp_path/'Mac Student 课程'
    original.mkdir()
    script = Path(__file__).resolve().parents[1]/'student_kit/macos/plugin_copy.py'
    source = original/'kit.py'
    source.write_bytes(b'# launcher')
    (original/'kit-files.json').write_text(json.dumps({'kit.py': sha(source.read_bytes())}))
    cache = tmp_path/'Application Support'
    args = [sys.executable, '-I', '-B', script, original, cache]
    dest = Path(subprocess.check_output(args).decode('utf8').strip())
    assert dest.parent == cache and (dest/'kit.py').read_bytes() == source.read_bytes()
    assert not (original/'marketplace').exists()
    (dest/'marketplace').mkdir()
    assert subprocess.check_output(args).decode('utf8').strip() == str(dest)
    (dest/'kit.py').write_bytes(b'changed')
    assert subprocess.run(args, capture_output=True).returncode != 0
    (original/'kit-files.json').write_text(json.dumps({'../escape': sha(b'changed')}))
    assert subprocess.run(args, capture_output=True).returncode != 0
    assert not (cache/'escape').exists()
