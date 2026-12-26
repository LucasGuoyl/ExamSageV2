"""Console-free Windows entry point for an extracted ExamSage student kit."""
import ctypes
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re
import sys

KIT = Path(__file__).resolve().parent
REQUIRED = frozenset({
    'ExamSage.exe', 'desktop.pyw', 'kit.py', 'src/examsage/study_desktop.py',
    'src/examsage/study_window.py', 'src/examsage/study_host.py',
    'ExamSage.ico', 'src/examsage/web/studio/examsage.png',
    'src/examsage/web/studio/index.html', 'src/examsage/web/studio/studio.js',
    'src/examsage/web/studio/studio.css', 'src/examsage/web/studio/studio-locale.js',
    'src/examsage/__init__.py', 'examples/study-guides.json',
    'src/examsage/web/studio/studio-topics.js', 'src/examsage/web/studio/studio-topics.css',
    'src/examsage/web/vendor/katex/katex.min.css', 'src/examsage/web/vendor/katex/katex.min.js',
    'src/examsage/web/vendor/katex/contrib/auto-render.min.js',
} | {
    f'examples/{collection}/{subject}/{asset}'
    for collection in ('course-packs', 'course-packs-en')
    for subject in ('physics', 'mathematics', 'literature', 'history')
    for asset in ('pack.json', 'lesson.txt')
} | {
    f'examples/{collection}/history/declaration-excerpt.txt'
    for collection in ('course-packs', 'course-packs-en')
})


def verify_files():
    """Catch partial extraction and accidental edits before importing kit code."""
    receipt = KIT / 'kit-files.json'
    if receipt.resolve(strict=True) != receipt or receipt.stat().st_size > 256_000:
        raise ValueError('Invalid kit manifest')
    files = json.loads(receipt.read_bytes())
    if not isinstance(files, dict) or not REQUIRED.issubset(files):
        raise ValueError('Incomplete kit')
    for name, digest in files.items():
        parts = name.split('/')
        if (not all(parts) or any(part in ('.', '..') or part.endswith((' ', '.')) for part in parts)
                or '\\' in name or ':' in name or PureWindowsPath(name).is_reserved()
                or not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest)):
            raise ValueError('Invalid kit entry')
        path = KIT.joinpath(*parts)
        if (path.resolve(strict=True) != path or not path.is_file() or
                path.stat().st_size > 16_777_216 or sha256(path.read_bytes()).hexdigest() != digest):
            raise ValueError('Bytes do not match kit manifest')


def main(check):
    verify_files()
    sys.path.insert(0, str(KIT / 'src'))
    from examsage.study_desktop import open_desktop
    from examsage.student_workspace import local_workspace, recipient_workspace_root
    if check:
        return
    open_desktop(local_workspace(recipient_workspace_root(), []))


if __name__ == '__main__':
    checking = sys.argv[1:] == ['--check']
    if sys.argv[1:] and not checking:
        sys.exit(2)
    try:
        main(checking)
    except Exception as error:
        if checking:
            sys.exit(4)
        message = ('ExamSage could not open. Extract the complete ZIP again and check that the Codex '
                   'desktop runtime is installed. Your course folder is separate from this download.\n\n'
                   '押题宝未能启动。请重新完整解压学生包，并检查 Codex 桌面运行环境。'
                   '已导入的课程保存在学生包之外。')
        if isinstance(error, RuntimeError):
            message = str(error)
        ctypes.windll.user32.MessageBoxW(None, message, 'ExamSage · 押题宝', 0x10)
        sys.exit(1)
