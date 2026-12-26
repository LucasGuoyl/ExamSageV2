"""Unpack the newest versioned download and verify the actual recipient directory."""
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
from zipfile import ZipFile


def verify(platform, target):
    assert platform in ('Windows', 'macOS')
    root = Path(__file__).resolve().parents[1]
    release = max((p for p in (root/'releases').iterdir()
                   if p.is_dir() and re.fullmatch(r'v\d+\.\d+\.\d+', p.name)),
                  key=lambda p: tuple(map(int, p.name[1:].split('.'))))
    package = release / f'ExamSage-Study-{platform}.zip'
    digest = sha256(package.read_bytes()).hexdigest()
    assert digest + '  ' + package.name in (release/'SHA256SUMS.txt').read_text('ascii').splitlines()
    print(release.name, package.name, digest)
    target.mkdir()
    with ZipFile(package) as zip_file:
        hashes = json.loads(zip_file.read('kit-files.json'))
        assert set(zip_file.namelist()) == set(hashes) | {'kit-files.json'}
        assert len(zip_file.infolist()) == len(hashes) + 1
        for entry in zip_file.infolist():
            assert not stat.S_ISLNK(entry.external_attr >> 16)
            assert all(p not in ('', '.', '..') for p in entry.filename.split('/'))
            assert ':' not in entry.filename and '\\' not in entry.filename
        if platform == 'macOS':
            assert sys.platform == 'darwin'
            subprocess.run(['/usr/bin/unzip', '-q', package, '-d', target], check=True)
        else:
            assert sys.platform == 'win32'
            zip_file.extractall(target)
            for name in ('Start ExamSage.bat', '开始学习.bat', 'ExamSage.exe', 'STUDENT-GUIDE.txt'):
                assert (target/name).is_file()
            assert (root.parent/'Start ExamSage.bat').is_file()
            assert (root.parent/'最新版启动入口/启动押题宝.bat').is_file()
        assert set(zip_file.namelist()) == {p.relative_to(target).as_posix()
                                             for p in target.rglob('*') if p.is_file()}
        for entry in zip_file.infolist():
            path = target / entry.filename
            assert path.read_bytes() == zip_file.read(entry), entry.filename
            if entry.filename in hashes:
                assert sha256(path.read_bytes()).hexdigest() == hashes[entry.filename]
            if platform == 'macOS':
                assert stat.S_IMODE(path.stat().st_mode) == stat.S_IMODE(entry.external_attr >> 16)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with Python assertions enabled')
    verify(sys.argv[1], Path(sys.argv[2]).resolve())
