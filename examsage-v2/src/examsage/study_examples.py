"""Four bundled, independently identifiable demonstrations, separate from personal uploads."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath

from .import_receipt import checked_child
from .student_import import import_selection


_PACKS = {
    'physics': ('物理示例 · 线性弹簧', 'Physics example · Linear spring', '物理', 'lecture'),
    'mathematics': ('数学示例 · 数学归纳法', 'Mathematics example · Induction', '数学', 'lecture'),
    'literature': ('文学示例 · 窗', 'Literature example · The Window', '文学', 'literary_text'),
    'history': ('历史示例 · 史料辨析', 'History example · Reading a declaration', '历史', 'lecture'),
}

# Worked answers are tied to the reviewed texts. A changed lesson must not pick up
# an old solution even if its filename and accompanying manifest are unchanged.
_LESSONS = {
    'physics': {
        'zh': 'f907987416348ffa94564a3d000ac3accf34aefaa20392aa12eab91549b409e7',
        'en': '7c6a27bfcd7642d4aa1772307faec197632e0b3777023f170bb4d161346a5bca',
    },
    'mathematics': {
        'zh': 'fa6e5a2a2134963690b993ff2dbdbd130badbb440d8abe04bcec383598425310',
        'en': 'b31a3deca5dc2f245bf706becaa7e5875b07d709a51e271903ef7364a22bf0e2',
    },
    'literature': {
        'zh': '5e5e52fca154ff076f386ac0f566acf783185646528d36c1126aca9fd7560300',
        'en': 'a83a59a3654e12b19950ba826ad3bc57b6997454c9f0ebc2b8a828b4624f0d80',
    },
    'history': {
        'zh': 'd97ec3c12c57a06f305865f0573ef3776c8daa75807c880771271ce38bae5700',
        'en': '98ba96518076102f459408a412d714007a7112d084bae9ef72dfdfd2bcbbab47',
    },
}
_EXCERPT = '56eeee1466d55a4af9f8c66b5b49ba64e4228328316366cde8f3095e21566b18'


def _key(subject, language):
    rows = [('lesson.txt', _PACKS[subject][3], _LESSONS[subject][language])]
    if subject == 'history':
        rows.append(('declaration-excerpt.txt', 'primary_source', _EXCERPT))
    return sorted(rows)


def identify(docs):
    actual = sorted((PurePosixPath(d.relative_path).name, d.kind, d.sha256) for d in docs)
    for subject in _PACKS:
        for lang in ('zh','en'):
            if actual == _key(subject, lang):
                return subject, lang
    return None


def open_example(desk, subject, language):
    if not isinstance(subject, str) or subject not in _PACKS or language not in ('zh', 'en'):
        raise ValueError('请选择有效的学科示例和语言。')
    zh, en, discipline, _ = _PACKS[subject]
    name = en if language == 'en' else zh
    folder = 'course-packs-en' if language == 'en' else 'course-packs'
    base = checked_child(Path(__file__).resolve().parents[2], Path('examples')/folder/subject)
    manifest = json.loads(checked_child(base,'pack.json').read_bytes())['manifest']
    docs = sorted((d['relative_path'], d['kind'], d['sha256']) for d in manifest['documents'])
    if docs != _key(subject, language):
        raise ValueError('示例与随包清单不符，请重新解压学生包。')
    files, labels = [], []
    for filename, kind, digest in docs:
        content = checked_child(base,filename).read_bytes()
        if sha256(content).hexdigest() != digest:
            raise ValueError('示例内容已改变，请重新解压学生包。')
        files.append((filename, BytesIO(content)))
        labels.append({'filename': filename, 'kind': kind})
    for course in desk.workspace.private_catalog():
        if course['name'] == name:
            binding, store = desk.tools._course(course['slug'])
            if identify(store.manifest(binding.scope).documents) == (subject, language):
                return course['slug']
    result = import_selection(desk.workspace.imports, name, subject.title() if language=='en' else discipline,
                              files, materials=labels, record_receipt=True)
    return 'upload-' + result['id']
