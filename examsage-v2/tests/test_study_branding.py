"""Check the public kit, including the actual images returned by the local server."""
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from examsage import study_host


class Icons(HTMLParser):
    def __init__(self):
        super().__init__()
        self.references = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'link' and attrs.get('rel') == 'icon':
            self.references['window'] = attrs['href']
        if tag == 'img' and 'brand-icon' in attrs.get('class', '').split():
            self.references['navigation'] = attrs['src']


def test_windows_kit_serves_approved_owl_offline(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    bundle = tmp_path / 'student.zip'
    subprocess.run([sys.executable, '-I', '-B', root / 'tools/build_student_kit.py', bundle],
                   check=True, cwd=tmp_path)
    with ZipFile(bundle) as kit:
        receipt = json.loads(kit.read('kit-files.json'))
        assert receipt['ExamSage.ico'] == hashlib.sha256(kit.read('ExamSage.ico')).hexdigest()
        assert receipt['ExamSage.ico'] == '9856165e7dcc3d0bb5f56ddcf34d668bb19b35cf4770ec427c29e11da2539a12'
        for path in kit.namelist():
            if path.startswith('src/examsage/web/studio/'):
                kit.extract(path, tmp_path)
    monkeypatch.setattr(study_host, 'WEB', tmp_path / 'src/examsage/web')
    for entry in ('/desktop/', '/zh/', '/en/'):
        icons = Icons()
        icons.feed(study_host._asset(entry)[1].decode('utf8'))
        assert set(icons.references) == {'window', 'navigation'}
        for href in icons.references.values():
            mime, image = study_host._asset(href)
            assert mime == 'image/png'
            assert hashlib.sha256(image).hexdigest() == 'b3231c106e022294fe4e35e36b0bc16ea3d4c2f96e989a8f76d6a158b7265ab0'
