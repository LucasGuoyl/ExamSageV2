"""Run the published Finder launchers and MCP commands on a disposable Mac user home."""
import base64
from http.client import HTTPConnection
import json
from pathlib import Path
import platform
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from test_student_distribution import call


def request(record, action, state=None, **fields):
    port = record['port']
    origin = f'http://127.0.0.1:{port}'
    args = {k:state[k] for k in ('revision','session_id','course_id')} if state else {}
    connection = HTTPConnection('127.0.0.1', port, timeout=10)
    try:
        connection.request('POST', '/api/studio', json.dumps({**args,'action':action,**fields}),
                                {'Content-Type':'application/json','Origin':origin,
                                 'X-ExamSage-Local':record['capability']})
        response = connection.getresponse()
        assert response.status == 200, (action,response.status)
        return json.loads(response.read())
    finally:
        connection.close()


def check_finder_launcher(kit, home, env):
    launcher = kit/'ExamSage.app/Contents/MacOS/ExamSage'
    process = subprocess.Popen([launcher], env=env, cwd=home)
    try:
        deadline = time.monotonic() + 360
        workspace = home/'Library/Application Support/ExamSage/student-workspaces'
        while time.monotonic() < deadline:
            assert process.poll() is None, 'Finder launcher stopped before starting its local study service'
            marker = next(workspace.rglob('studio-active.json'), None)
            if marker:
                break
            time.sleep(.25)
        else:
            raise TimeoutError('The local study window did not become ready')
        record = json.loads(marker.read_bytes())
        state = request(record, 'state')
        assert state['courses'] == []
        state = request(record, 'example', state, language='en')
        assert state['courses'][0]['name'] == 'Physics example · Linear spring'
        state = request(record, 'import', state, name='Field notes 课程', subject='Physics',
                        files=[{'name':'课件.txt','role':'lecture',
                                'data':base64.b64encode(b'Hooke spring stiffness is 200 N/m.').decode()}])
        imported = state['course_id']
        # A warm launch must reopen the same instance, preserving the newly selected course.
        for command in ('Start ExamSage.command', '开始学习.command'):
            subprocess.run([kit/command], env=env, cwd=home, check=True, timeout=30)
            assert json.loads(marker.read_bytes())['instance'] == record['instance']
            assert request(record, 'state')['course_id'] == imported
        assert json.loads(marker.read_bytes())['instance'] == record['instance']
        assert request(record, 'state')['course_id'] == imported
        return imported
    finally:
        if process.poll() is None:
            process.send_signal(signal.SIGINT)
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def main():
    assert sys.platform == 'darwin'
    kit = Path(sys.argv[1]).resolve()
    with TemporaryDirectory(prefix='student home ') as temp:
        home = Path(temp).resolve()
        env = {'HOME':str(home), 'PATH':'/usr/bin:/bin:/usr/sbin:/sbin',
               'TMPDIR':str(home), 'LANG':'en_US.UTF-8'}
        course = check_finder_launcher(kit, home, env)
        installed, = (home/'Library/Application Support/ExamSage/runtimes').glob('*/bin/python3.12')
        subprocess.run([installed, '-I', '-c',
                        'import platform,sys,tkinter; assert platform.machine()==sys.argv[1] and sys.version_info[:2]==(3,12)',
                        platform.machine()], env=env, check=True)
        root = kit/'ExamSage.app/Contents/Resources/kit'
        result = subprocess.check_output([root/'macos/start.sh','prepare','--language','en'],
                                         cwd=home, env=env).decode('utf8').strip()
        marketplace = Path(result)
        assert marketplace.is_relative_to(home/'Library/Application Support/ExamSage/plugin-kits')
        assert not (root/'marketplace').exists()
        personal = marketplace/'examsage-student-courses'
        listing = call(personal, env, 'list_courses', {})['structuredContent']['courses']
        assert any(row['course_id']==course and row['name']=='Field notes 课程' for row in listing)
        demos = marketplace/'examsage-student-demos'
        page = call(demos, env, 'get_source_page', {'course_id':'demo-physics','document_id':'lesson','page':2})
        assert '0.05 m' in str(page['structuredContent']['records']) and page['structuredContent']['sources']
    print('PASS: native runtime, first launch, reopen, import, persistent courses, four-subject plugin source page.')


if __name__ == '__main__':
    main()
