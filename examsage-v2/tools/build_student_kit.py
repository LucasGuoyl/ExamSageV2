"""Create the Windows or macOS student ZIP from a closed list of first-party inputs."""
from hashlib import sha256
import json
import plistlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from examsage.plugin_package import MODULES

KIT_MODULES = ['course_draft.py','course_pack.py','course_reader.py','course_library_import.py',
               'paper_topics.py','student_import.py','plugin_package.py','windows_codex.py',
               'study_links.py','study_host.py','study_examples.py','study_topics.py','exam_preparation.py',
               'study_window.py','study_view.py','study_reader.py','chat_store.py','chat_runner.py','chat_service.py',
               'chat_models.py','model_runtime.py','learning_state.py','study_review.py']


APP = 'ExamSage.app/Contents/'
MAC_ENTRY = APP + 'MacOS/ExamSage'
MAC_KIT = APP + 'Resources/kit/'


def manifest(files):
    hashes = {name: sha256(data).hexdigest() for name, data in sorted(files.items())}
    return json.dumps(hashes, indent=2, ensure_ascii=False).encode('utf-8')


def finder_app(files):
    """Keep the application self-contained, including when macOS translocates it."""
    folder = ROOT / 'student_kit' / 'macos'
    for name in ('start.sh', 'requirements.txt', 'python-runtime.tsv', 'plugin_copy.py'):
        files['macos/' + name] = (folder / name).read_bytes()
    files['kit-files.json'] = manifest(files)
    result = {MAC_KIT + name: data for name, data in files.items()}
    result[APP + 'Info.plist'] = plistlib.dumps({
        'CFBundleIdentifier': 'io.github.lucasguoyl.examsage',
        'CFBundleName': 'ExamSage', 'CFBundleDisplayName': 'ExamSage',
        'CFBundleExecutable': 'ExamSage', 'CFBundleIconFile': 'ExamSage.icns',
        'CFBundlePackageType': 'APPL', 'CFBundleInfoDictionaryVersion': '6.0',
        'CFBundleShortVersionString': '3.1.5', 'CFBundleVersion': '3.1.5',
        'LSMinimumSystemVersion': '13.0',
    })
    result[MAC_ENTRY] = (folder / 'ExamSage').read_bytes()
    result[APP + 'Resources/ExamSage.icns'] = (folder / 'ExamSage.icns').read_bytes()
    for name in ('MAC-START-HERE.txt', 'MAC-START-HERE-zh.txt'):
        result[name] = (ROOT / 'student_kit' / name).read_bytes()
    for name, action in [('Start ExamSage.command','study --language en'), ('开始学习.command','study --language zh'),
                         ('Register Student Plugins.command','register --language en'), ('Import Course Files.command','picker --language en')]:
        result[name] = ('#!/bin/sh\nset -eu\ncd -P "$(dirname "$0")"\n'
                        f'exec /bin/sh "./{MAC_KIT}macos/start.sh" {action}\n').encode('ascii')
    return result


def build(output, *, platform='windows'):
    if platform not in ('windows', 'macos'):
        raise ValueError('Choose windows or macos')
    files = {f'src/examsage/{name}':(ROOT/'src/examsage'/name).read_bytes()
             for name in MODULES + KIT_MODULES}
    for name in ('examples/study-guides.json','plugin/skills/course-study/SKILL.md','src/examsage/web/course-reader.html'):
        files[name] = (ROOT/name).read_bytes()
    web = ROOT/'src/examsage/web'
    assets = [web/'studio'/name for name in ('index.html','examsage.png','studio.css','studio.js','studio-locale.js','studio-topics.js','studio-topics.css')]
    katex = web/'vendor/katex'
    assets.extend(katex/name for name in ('katex.min.css','katex.min.js','contrib/auto-render.min.js','LICENSE','PROVENANCE.json'))
    assets.extend(sorted((katex/'fonts').glob('KaTeX_*.woff2')))
    for path in assets:
        files[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    files['src/examsage/paper_topics.json'] = b'{}\n'
    for subject in ('physics','mathematics','literature','history'):
        docs = ['pack.json','lesson.txt']
        if subject == 'history':
            docs.append('declaration-excerpt.txt')
        for collection in ('course-packs', 'course-packs-en'):
            for doc in docs:
                name = f'examples/{collection}/{subject}/{doc}'
                files[name] = (ROOT/name).read_bytes()
    files['kit.py'] = (ROOT/'student_kit/kit.py').read_bytes()
    if platform == 'macos':
        files = finder_app(files)
    else:
        sys.path.insert(0, str(ROOT/'tools'))
        from build_windows_student_app import checked_application
        files['ExamSage.exe'] = checked_application()
        files.update(windows_launchers())
        files['src/examsage/study_desktop.py'] = (ROOT/'src/examsage/study_desktop.py').read_bytes()
        for name in ('学生使用说明.txt','STUDENT-GUIDE.txt','desktop.pyw','Create Desktop Shortcut.ps1','ExamSage.ico'):
            files[name] = (ROOT/'student_kit'/name).read_bytes()
    files['kit-files.json'] = manifest(files)
    output = Path(output).resolve()
    output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists():
        raise FileExistsError('Choose a new ZIP filename')
    with TemporaryDirectory(dir=output.parent) as folder:
        temp = Path(folder)/'kit.zip'
        with ZipFile(temp,'x',compression=ZIP_DEFLATED) as archive:
            for name, data in sorted(files.items()):
                item = ZipInfo(name,(2026,1,1,0,0,0))
                item.compress_type = ZIP_DEFLATED
                if platform == 'macos':
                    item.create_system = 3
                    executable = name == MAC_ENTRY or name.endswith(('.command', '.sh'))
                    item.external_attr = (0o100755 if executable else 0o100644) << 16
                else:
                    item.create_system = 0  # Stable Windows ZIP metadata on every build host.
                archive.writestr(item,data)
        temp.rename(output)


def windows_launchers():
    files = {}
    for name, action in [('开始学习.bat','study'),('1-登记学生插件.bat','register'),('2-导入自己的课件.bat','picker'),
                         ('Start ExamSage.bat','study --language en'),
                         ('Register Student Plugins.bat','register --language en'),
                         ('Import Course Files.bat','picker --language en')]:
        # Only fixed commands run on double-click. Student paths come from the file picker.
        lines = ['@echo off','setlocal DisableDelayedExpansion',
                 'set "runtime=%USERPROFILE%\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\python\\python.exe"',
                 'if exist "%runtime%" goto ready','echo Codex desktop Python runtime was not found.',
                 'echo Open the included student guide for requirements.','pause','exit /b 1',':ready',
                 f'"%runtime%" -I -B -X utf8 "%~dp0kit.py" {action}','set "result=%errorlevel%"','pause','exit /b %result%']
        files[name] = ('\r\n'.join(lines)+'\r\n').encode('ascii')
    return files


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--platform', choices=('windows','macos'), default='windows')
    args = parser.parse_args()
    build(args.output, platform=args.platform)
