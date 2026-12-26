from hashlib import sha256
from importlib.util import find_spec
import json
import sys
import threading
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir

def checked_source(folder):
    """Never let the developer install stand in for a missing or broken extraction."""
    root = folder.resolve(strict=True)
    receipt = root/'kit-files.json'
    if receipt.resolve(strict=True) != receipt or receipt.stat().st_size > 256_000:
        raise ValueError('Invalid kit receipt')
    files = json.loads(receipt.read_bytes())
    required = {'src/examsage/__init__.py', 'src/examsage/study_host.py',
                'src/examsage/web/studio/index.html', 'src/examsage/web/studio/studio.js',
                'examples/course-packs-en/physics/pack.json', 'examples/course-packs-en/physics/lesson.txt'}
    if not isinstance(files, dict) or not required.issubset(files):
        raise ValueError('Incomplete kit receipt')
    for name, digest in files.items():
        if not all(name.split('/')) or '\\' in name or ':' in name or '..' in name.split('/'):
            raise ValueError('Invalid file name')
        candidate = root/name
        if (candidate.resolve(strict=True) != candidate or not candidate.is_relative_to(root)
                or not candidate.is_file() or candidate.stat().st_size > 16_777_216
                or sha256(candidate.read_bytes()).hexdigest() != digest):
            raise ValueError('Kit file differs from the supplied manifest')
    return root/'src'


kit, tests = map(Path, sys.argv[1:])
source = checked_source(kit)
sys.path[:0] = [str(source), str(tests.resolve(strict=True))]
entry = source/'examsage/__init__.py'
spec = find_spec('examsage')
if not spec or not spec.origin or Path(spec.origin).resolve() != entry:
    raise ImportError('ExamSage resolved outside the extracted kit')
import examsage
if Path(examsage.__file__).resolve() != entry:
    raise ImportError('Unexpected ExamSage package')
from examsage.source_paths import source_path
from examsage.model_runtime import SubscriptionRuntime
from examsage.student_workspace import Principal, StudentWorkspace
from examsage.study_window import StudyDesk
from examsage.study_host import Studio, StudioHTTP
from test_model_runtime import Wire, completed

def runtime(folder):
    def wire():
        event = {'id':'tool1', 'method':'item/tool/call', 'params':{
            'threadId':'t1', 'turnId':'u1', 'callId':'c1', 'tool':'search_evidence',
            'arguments':{'query':'spring stiffness'}}}
        answer = json.dumps({'paragraphs':[{'text':'The stiffness is 200 N/m.',
            'kind':'source', 'citations':['E1']}], 'limitations':[
                'little_or_no_native_text', 'image_inventory_failed:ValueError',
                'Lab note: compare with the uncropped figure.']})
        return Wire(events=[event, *completed(answer)])
    return SubscriptionRuntime(folder, transport_factory=wire)

# The importer writes through long Windows paths. Use the same path form on cleanup.
with TemporaryDirectory(dir=source_path(Path(gettempdir()))) as folder:
    with closing(StudyDesk(StudentWorkspace(Path(folder), Principal('language-test', frozenset())), runtime_factory=runtime)) as desk:
        with StudioHTTP(Studio(desk)) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            print('http://' + server.authority + '/en/#' + server.capability, flush=True)
            sys.stdin.readline()
            server.shutdown()
            thread.join()
