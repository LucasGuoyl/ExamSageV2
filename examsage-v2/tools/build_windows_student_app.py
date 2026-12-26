"""Build the portable Windows GUI entry. The kit builder reuses these exact bytes on any OS."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

KIT = Path(__file__).resolve().parents[1] / 'student_kit'
INPUTS = ('ExamSageLauncher.cs', 'ExamSage.ico', 'desktop.pyw')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def checked_application():
    """Refuse a stale launcher after its entry point or its source changes."""
    receipt = json.loads((KIT/'windows-launcher.json').read_bytes())
    app = (KIT/'ExamSage.exe').read_bytes()
    observed = {name: sha((KIT/name).read_bytes()) for name in INPUTS}
    observed['ExamSage.exe'] = sha(app)
    if receipt != observed or not app.startswith(b'MZ'):
        raise ValueError('Rebuild the launcher with tools/build_windows_student_app.py on Windows.')
    return app


def build():
    if os.name != 'nt':
        raise SystemExit('Rebuild the launcher on Windows with .NET Framework 4.')
    windows = Path(os.environ['SystemRoot'])
    if not windows.is_absolute():
        raise ValueError('Missing Windows folder')
    compiler = next(path for name in ('Framework64', 'Framework')
                    if (path := windows/'Microsoft.NET'/name/'v4.0.30319/csc.exe').is_file())
    inputs = {name: (KIT/name).read_bytes() for name in INPUTS}
    receipt = {name: sha(data) for name, data in inputs.items()}
    code = inputs['ExamSageLauncher.cs'].decode('utf8')
    if code.count('__ENTRY_SHA256__') != 1:
        raise ValueError('Expected one entry fingerprint')
    with tempfile.TemporaryDirectory(dir=KIT) as folder:
        tmp = Path(folder)
        (tmp/'ExamSage.cs').write_text(code.replace('__ENTRY_SHA256__', receipt['desktop.pyw'].upper()),
                                       encoding='utf-8-sig')
        (tmp/'ExamSage.ico').write_bytes(inputs['ExamSage.ico'])
        env = {k: os.environ[k] for k in ('SystemRoot','WINDIR','TEMP','TMP','PATH') if k in os.environ}
        subprocess.run([str(compiler), '/noconfig', '/nologo', '/target:winexe', '/optimize+', '/debug-',
                        '/reference:System.dll', '/reference:System.Windows.Forms.dll', '/win32icon:ExamSage.ico',
                        '/out:ExamSage.exe', 'ExamSage.cs'], check=True, cwd=tmp, env=env, timeout=30)
        exe = tmp/'ExamSage.exe'
        receipt['ExamSage.exe'] = sha(exe.read_bytes())
        index = tmp/'windows-launcher.json'
        index.write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n', encoding='ascii', newline='\n')
        exe.replace(KIT/exe.name)
        index.replace(KIT/index.name)
    print('Windows student launcher', sha(checked_application()))


if __name__ == '__main__':
    build()
