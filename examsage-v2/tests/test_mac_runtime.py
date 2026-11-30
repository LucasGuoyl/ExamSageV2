"""macOS receiver contracts with isolated accounts, directories and local fixtures."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from examsage import model_runtime, plugin_package, student_workspace, study_host, windows_codex
from examsage.source_paths import source_path


def test_mac_course_root_belongs_to_the_mac_user(tmp_path, monkeypatch):
    home = tmp_path / 'student home'
    home.mkdir()
    monkeypatch.setattr(sys, 'platform', 'darwin')
    monkeypatch.setattr(Path, 'home', classmethod(lambda cls: home))
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path / 'old Windows location'))
    actual = student_workspace.recipient_workspace_root()
    assert actual == source_path(home/'Library'/'Application Support'/'ExamSage'/'student-workspaces')
    if os.name == 'posix':
        assert actual.stat().st_mode & 0o077 == 0


@pytest.mark.parametrize('per_user', [False, True])
@pytest.mark.parametrize('bundle_entry', [
    'Codex.app/Contents/Resources/codex',
    'ChatGPT.app/Contents/Resources/codex',
    'ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex',
])
def test_finder_resolves_existing_mac_app_without_shell_path(tmp_path, monkeypatch, per_user, bundle_entry):
    tmp_path = source_path(tmp_path)  # macOS bundles can exceed a Windows test host's legacy path limit.
    home = tmp_path / 'home'
    apps = tmp_path / 'machine applications'
    monkeypatch.setattr(sys, 'platform', 'darwin')
    monkeypatch.setattr(Path, 'home', classmethod(lambda cls: home))
    monkeypatch.setattr(windows_codex, 'MAC_APPLICATIONS', apps, raising=False)
    monkeypatch.setattr(model_runtime.shutil, 'which', lambda name: None)
    monkeypatch.setattr(windows_codex, '_package_names', lambda: [])
    location = home / 'Applications' if per_user else apps
    program = location/bundle_entry
    program.parent.mkdir(parents=True)
    program.touch()
    program.chmod(0o755)
    assert windows_codex.registered_cli() == program
    assert model_runtime.resolve_program(tmp_path) == str(program)


def test_mac_app_server_receives_home_but_no_account_overrides(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, 'platform', 'darwin')
    fake_env = {'HOME': str(tmp_path), 'TMPDIR': str(tmp_path/'temp'), 'PATH': '/usr/bin:/bin',
                'OPENAI_API_KEY': 'unused', 'CODEX_HOME': 'unused', 'OPENAI_BASE_URL': 'unused',
                'CODEX_ACCESS_TOKEN': 'unused', 'DYLD_LIBRARY_PATH': 'unused'}
    assert model_runtime.safe_environment(fake_env) == {k: fake_env[k] for k in ('HOME','TMPDIR','PATH')}


def test_english_mac_recovery_names_a_mac_launcher(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, 'platform', 'darwin')
    monkeypatch.setattr(study_host.webbrowser, 'open_new_tab', lambda url: False)
    monkeypatch.delenv('ProgramFiles(x86)', raising=False)
    monkeypatch.delenv('ProgramFiles', raising=False)
    with pytest.raises(RuntimeError, match=r'Start ExamSage\.command'):
        study_host._launch('http://127.0.0.1:8000/en/')
    ws = student_workspace.StudentWorkspace(tmp_path, student_workspace.Principal('fixture',frozenset()))
    def busy(workspace):
        raise study_host.StudentServerBusy('busy')
    monkeypatch.setattr(study_host, 'StudyDesk', busy)
    with pytest.raises(study_host.StudentServerBusy, match=r'Start ExamSage\.command'):
        study_host.open_studio(workspace=ws, language='en')


def test_mac_plugin_has_a_posix_launcher_and_preserves_the_python_environment(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, 'platform', 'darwin')
    plugin = tmp_path / "a student's demo"
    interpreter = Path(sys.executable)
    if os.name == 'posix':
        # A venv's python binary usually links to the base interpreter.
        # The executable spelling in the Codex config selects the venv packages.
        interpreter_dir = tmp_path/"student's venv"/'bin'
        interpreter_dir.mkdir(parents=True)
        interpreter = interpreter_dir/'python'
        interpreter.symlink_to(sys.executable)
    plugin_package.build_package(plugin, None, [], interpreter, recipient=True)
    native = json.loads((plugin/'.mcp.json').read_bytes())['mcpServers']['examsage']
    assert native['command'] == str(interpreter)
    mcp = json.loads((plugin/'mcp.json').read_bytes())['mcpServers']['examsage']
    launcher = plugin/mcp['command']
    assert launcher.read_bytes().startswith(b'#!/bin/sh\n')
    if os.name == 'posix':
        # The configured executable and wrapper both safely forward the generated server path.
        (plugin/'server.py').write_text('import sys; print(sys.argv[0], sys.flags.isolated)', encoding='utf-8')
        result = subprocess.run([str(launcher)], check=True, capture_output=True, text=True, cwd=tmp_path)
        assert result.stdout.strip() == f'{plugin}/server.py 1'


def test_mac_demo_plugin_lists_its_course_after_relocation(tmp_path, monkeypatch):
    from test_plugin_candidates import list_packaged_courses
    monkeypatch.setattr(sys, 'platform', 'darwin')
    plugin = tmp_path/'prepared'
    plugin_package.build_package(plugin, None, ['demo-physics'], Path(sys.executable),
                                 recipient=True, language='en')
    moved = plugin.rename(tmp_path/"student's installed plugin")
    # The direct Codex configuration is portable; the convenience wrapper is POSIX shell.
    configs = ['.mcp.json', 'mcp.json'] if os.name == 'posix' else ['.mcp.json']
    for name in configs:
        server = json.loads((moved/name).read_bytes())['mcpServers']['examsage']
        courses = list_packaged_courses(moved, server)
        assert [course['course_id'] for course in courses] == ['demo-physics']
