"""Check the archive exactly as a Mac recipient downloads it, including Unix modes."""
import hashlib
import json
import stat
from pathlib import Path
from zipfile import ZipFile

from importlib.util import module_from_spec, spec_from_file_location

ROOT = Path(__file__).resolve().parents[1]
spec = spec_from_file_location('student_builder', ROOT / 'tools/build_student_kit.py')
builder = module_from_spec(spec)
spec.loader.exec_module(builder)


def test_mac_kit_is_reproducible_and_finder_can_launch_it(tmp_path):
    first, second = tmp_path/'one.zip', tmp_path/'two.zip'
    builder.build(first, platform='macos')
    builder.build(second, platform='macos')
    assert first.read_bytes() == second.read_bytes()
    with ZipFile(first) as kit:
        contents = set(kit.namelist())
        assert len(contents) == len(kit.infolist())
        commands = {'Start ExamSage.command', '开始学习.command',
                    'Register Student Plugins.command', 'Import Course Files.command'}
        assert commands <= contents and not any(n.endswith('.bat') for n in contents)
        root = 'ExamSage.app/Contents/Resources/kit/'
        for name in commands | {root + 'macos/start.sh', 'ExamSage.app/Contents/MacOS/ExamSage'}:
            entry = kit.getinfo(name)
            assert entry.create_system == 3
            assert stat.S_IMODE(entry.external_attr >> 16) == 0o755
            assert kit.read(name).startswith(b'#!/bin/sh\n') and b'\r' not in kit.read(name)
        assert {'MAC-START-HERE.txt', 'MAC-START-HERE-zh.txt'} <= contents
        for name in ('macos/requirements.txt', 'macos/python-runtime.tsv', 'kit.py',
                     'examples/course-packs-en/physics/lesson.txt', 'src/examsage/web/studio/studio.js'):
            assert root + name in contents
        manifest = json.loads(kit.read('kit-files.json'))
        assert contents == set(manifest) | {'kit-files.json'}
        assert all(hashlib.sha256(kit.read(n)).hexdigest() == digest for n, digest in manifest.items())
        assert json.loads(kit.read(root + 'src/examsage/paper_topics.json')) == {}
        assert not any(n.startswith(root + 'data/') or '/.git/' in n for n in contents)
        assert not any(n.startswith(('data/', '.git/')) or n.endswith('.sqlite3') for n in contents)
