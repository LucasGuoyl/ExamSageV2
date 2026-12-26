"""A window-scoped Windows launcher. Keep the loopback socket across worker exits."""
from contextlib import closing, ExitStack
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import multiprocessing
from pathlib import Path
import secrets
import time
from urllib.parse import urlsplit

from .chat_store import StudentServerBusy, student_process_lock
from .import_receipt import checked_child
from .ingest import atomic_json
from .study_host import IDLE_SECONDS, Studio, StudioHTTP, _launch, _publish_instance, _reopen, _serve_until_idle
from .study_window import StudyDesk


def window_alive(window):
    hwnd, pid = window
    owner = wintypes.DWORD()
    user = ctypes.windll.user32
    handle = wintypes.HWND(hwnd)
    user.GetWindowThreadProcessId(handle, ctypes.byref(owner))
    return owner.value == pid and bool(user.IsWindowVisible(handle))


def focus_window(window):
    user = ctypes.windll.user32
    handle = wintypes.HWND(window[0])
    if user.IsIconic(handle):
        user.ShowWindowAsync(handle, 9)  # SW_RESTORE
    user.SetForegroundWindow(handle)


def launch_window(url):
    """Identify this Edge app by its temporary startup title, even with old tabs open."""
    title = f'ExamSage · {urlsplit(url).port}'
    user = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, unused):
        handle = wintypes.HWND(hwnd)
        if user.IsWindowVisible(handle):
            label = ctypes.create_unicode_buffer(256)
            user.GetClassNameW(handle, label, len(label))
            if label.value.startswith('Chrome_WidgetWin_'):
                user.GetWindowTextW(handle, label, len(label))
                if title in label.value:
                    pid = wintypes.DWORD()
                    user.GetWindowThreadProcessId(handle, ctypes.byref(pid))
                    found.append((hwnd, pid.value))
                    return False
        return True

    _launch(url)
    until = time.monotonic() + 15
    while time.monotonic() < until:
        user.EnumWindows(visit, 0)
        if found:
            return found[0]
        time.sleep(.12)
    # Non-Edge default browsers keep the normal heartbeat lifetime.
    return None


def _worker(workspace, listener, capability, instance, channel):
    try:
        desk = StudyDesk(workspace)
    except StudentServerBusy:
        channel.send('busy')
        return
    with closing(desk), listener:
        studio = getattr(workspace, 'studio_factory', Studio)(desk)
        # Commands from a pre-crash page must synchronize before mutating the desk.
        studio.revision = secrets.randbits(48)
        while True:
            with StudioHTTP(studio, listener=listener.dup()) as server:
                server.capability = capability
                server.instance = instance
                server.timeout = .4
                channel.send('ready')
                while not channel.poll():
                    if not multiprocessing.parent_process().is_alive():
                        return
                    server.handle_request()
                if channel.recv() == 'browser':
                    _serve_until_idle(server)
                    return
            # ThreadingHTTPServer has now drained accepted requests, including sends
            # that had not assigned a run ID yet. Keep the desk until the answer ends.
            while desk.run_id and desk.result(desk.run_id)['status'] == 'running':
                if channel.poll(.25) and channel.recv() == 'resume':
                    break
            else:
                return


def _watch_window(process, control, window, window_file, launch, url):
    wake = checked_child(window_file.parent, 'reopen')
    if window is None:
        control.send('browser')
    while process.is_alive():
        if window and not window_alive(window):
            wake.unlink(missing_ok=True)
            atomic_json(window_file, 'closing')
            control.send('close')
            while process.is_alive() and not wake.exists():
                process.join(.15)
            if not process.is_alive():
                return
            control.send('resume')
            if not control.poll(30) or control.recv() != 'ready':
                raise RuntimeError('学习窗口恢复超时，请重新打开押题宝。')
            window = launch(url)
            atomic_json(window_file, window)
            if window is None:
                control.send('browser')
        process.join(.4)


def _run_service(workspace, endpoint, marker, window_file, launch):
    context = multiprocessing.get_context('spawn')
    crashes = []
    url = 'http://' + endpoint.authority + '/desktop/#' + endpoint.capability
    while True:
        control, child = context.Pipe()
        process = context.Process(name='ExamSage study service', target=_worker,
                                  args=(workspace, endpoint.socket, endpoint.capability,
                                        endpoint.instance, child))
        process.start()
        child.close()
        try:
            if not control.poll(30):
                raise RuntimeError('学习服务启动超时，请重新打开押题宝。')
            if control.recv() == 'busy':
                if not window_file.exists() and _reopen(marker, _launch):
                    return
                raise StudentServerBusy('课程正在其他窗口中使用，请稍后再次打开。')
            if not window_file.exists():
                _publish_instance(marker, endpoint)
                window = launch(url)
                atomic_json(window_file, window)
            else:
                window = json.loads(window_file.read_bytes())
                if window == 'closing':
                    return
            _watch_window(process, control, window, window_file, launch, url)
            if process.exitcode == 0:
                return
        except (EOFError, BrokenPipeError, ConnectionResetError):
            # Even a worker that exits before announcing readiness counts towards
            # the same retry limit. A peer requesting reopen will retry the lock.
            if window_file.exists() and json.loads(window_file.read_bytes()) == 'closing':
                return
        finally:
            control.close()
            if process.is_alive():
                process.terminate()
            process.join()
            process.close()
        now = time.monotonic()
        crashes = [t for t in crashes if now - t < 60]
        crashes.append(now)
        if len(crashes) > 3:
            raise RuntimeError('学习服务在一分钟内多次退出，已停止重试。请重新打开押题宝。')
        time.sleep(.25 * len(crashes))


def _remove_our_marker(marker, instance):
    # A legacy browser launcher may already have claimed the workspace.
    try:
        record = json.loads(marker.read_bytes())
    except (OSError, ValueError):
        return
    if isinstance(record, dict) and record.get('instance') == instance:
        marker.unlink(missing_ok=True)


def _desktop_build():
    """Compare only our code and packaged UI. Never read a user's study records."""
    root = Path(__file__).resolve().parent
    digest = sha256()
    for pattern in ('*.py', 'windows_voice.ps1', 'web/insurance-*', 'web/speech-capture.js',
                    'web/studio/examsage.png', 'web/studio/*.html', 'web/studio/*.js', 'web/studio/*.css'):
        for entry in sorted(root.glob(pattern)):
            relative = entry.relative_to(root)
            path = checked_child(root, relative)
            if path.is_file():
                digest.update(relative.as_posix().encode('utf8') + b'\0')
                digest.update(sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def _upgrade_prompt(*, browser=False):
    # Window ownership stays with the student. Never close another window or
    # interrupt a running request. A second launch can wait for the existing lock.
    message = ('新版押题宝已就绪。之前的窗口仍在运行。\n\n'
               '请先复制未发送的文字。点「确定」后，请在 3 分钟内自行关闭旧窗口，'
               '新版会自动打开。点「取消」可继续使用旧版。\n\n'
               'An update is ready. Copy unsent text first. Choose OK, then close the old '
               'window within 3 minutes to open the update. Cancel keeps the current window.')
    if browser:
        message = ('另一浏览器标签页仍在使用旧版。请复制未发送的文字。选择「确定」后，'
                   '请在 3 分钟内关闭旧版押题宝的所有标签页。服务可能再用约 10 分钟退出，'
                   '随后会自动打开新版。选择「取消」可保留旧版。\n\n'
                   'A previous version is using a browser tab. Copy unsent text. Choose OK and close '
                   'all previous ExamSage tabs within 3 minutes. The update opens after the old service '
                   'exits, which can take another 10 minutes. Cancel keeps the previous version.')
    return ctypes.windll.user32.MessageBoxW(None, message, '押题宝 · ExamSage', 0x10141) == 1


def _same_build(path, expected):
    try:
        return path.stat().st_size <= 160 and json.loads(path.read_bytes()) == expected
    except (OSError, ValueError, RecursionError):
        return False


def open_desktop(workspace, launch=launch_window):
    folder = checked_child(workspace.chats, 'study-window')
    marker = checked_child(folder, 'studio-active.json')
    desktop = checked_child(folder, 'desktop')
    window_file = checked_child(desktop, 'window.json')
    build_file = checked_child(desktop, 'build.json')
    build = _desktop_build()
    waiting_for_upgrade = False
    deadline = time.monotonic() + 35
    with ExitStack() as stack:
        while True:
            try:
                stack.enter_context(student_process_lock(desktop))
                break
            except StudentServerBusy:
                try:
                    current = json.loads(window_file.read_bytes())
                    same = _same_build(build_file, build)
                    if current == 'closing' and same:
                        checked_child(desktop, 'reopen').touch()
                    if current is None and same and _reopen(marker, _launch):
                        return
                    known = (isinstance(current, list) and len(current) == 2
                             and all(type(n) is int and n > 0 for n in current)
                             and window_alive(tuple(current)))
                    if known or current is None:
                        if not waiting_for_upgrade or same:
                            if known:
                                focus_window(tuple(current))
                            if same and known:
                                return
                            if not same:
                                browser = current is None
                                if not (_upgrade_prompt(browser=True) if browser else _upgrade_prompt()):
                                    return
                                waiting_for_upgrade = True
                                deadline = time.monotonic() + 180 + (IDLE_SECONDS + 30 if browser else 0)
                except (OSError, ValueError):
                    pass
                if time.monotonic() >= deadline:
                    if waiting_for_upgrade:
                        raise StudentServerBusy('旧版仍在运行。请在保存草稿并关窗后重新打开押题宝。'
                                                '\nClose the previous window after saving your draft and reopen ExamSage.')
                    raise StudentServerBusy('押题宝正在启动或保存回答，请稍后再试。')
                time.sleep(.15)
        window_file.unlink(missing_ok=True)
        with StudioHTTP(None) as endpoint:
            try:
                atomic_json(build_file, build)
                _run_service(workspace, endpoint, marker, window_file, launch)
            finally:
                window_file.unlink(missing_ok=True)
                build_file.unlink(missing_ok=True)
                checked_child(desktop, 'reopen').unlink(missing_ok=True)
                _remove_our_marker(marker, endpoint.instance)
