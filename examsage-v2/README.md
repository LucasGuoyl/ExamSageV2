<img src="../assets/examsage.png" width="64" height="64" alt="ExamSage owl">

# ExamSage V2 development guide

This directory contains the course importer, evidence retrieval tools, conversation host and browser study window. Students can [download the Windows 3.1.5 public beta](releases/v3.1.5/ExamSage-Study-Windows.zip?raw=1) and open `ExamSage.exe` after extracting it. The [Mac 3.1.5 public beta](releases/v3.1.5/ExamSage-Study-macOS.zip?raw=1) opens with `ExamSage.app`. See the [student guide](../README.en.md) for setup and course import.

## Windows and Mac public beta 3.1.5

The Windows and Mac archives and their [SHA-256 checksums](releases/v3.1.5/SHA256SUMS.txt) are in `releases/v3.1.5/`. The version identifies the distributed app, both platform launchers and student guides. The bundled Python package still declares `2.0.0a1`. Use the archive checksum to identify the exact beta build.

The workflows use the newest versioned directory under `releases/`. A release needs both ZIPs, checksums and matching guide links. Run `python -m pytest tests/test_general_release.py tests/test_study_branding.py` to compare each shipped file, its permissions and the official owl against a clean build. Windows also checks the native launcher. Apple silicon and Intel each run the bundled executable and verify the runtime architecture.

## Build the student ZIP

Use Python 3.11 or 3.12. Open PowerShell in this `examsage-v2` directory. The output ZIP must have a new filename.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe tools\build_student_kit.py dist\ExamSage-Study-Windows.zip
Get-FileHash dist\ExamSage-Study-Windows.zip -Algorithm SHA256
```

The release workflow records the expected SHA-256 for the distributed archive. Inside the ZIP, `kit-files.json` contains a SHA-256 digest for every payload file. The workflow builds the kit again from source and checks its contents against the downloaded and extracted editions. [Release verification](../.github/workflows/student-release.yml)

## Find the implementation

- [Application modules](src/examsage/) cover import, search, source-linked multi-turn answers, original-page reading, review progress and local course tools. The student browser interface lives in [web/studio](src/examsage/web/studio/).
- The [student entry point](student_kit/kit.py), [course-study skill](plugin/skills/course-study/SKILL.md) and [builder](tools/build_student_kit.py) make up the downloadable kit. The source and kit both include the local KaTeX renderer with its [licence and provenance](src/examsage/web/vendor/katex/).
- The [tests](tests/) generate small course materials for regression checks. Some additional integration tests require the maintainer’s licensed course snapshots. The public [demo packs](examples/course-packs/README.md) provide four shareable examples.
- The archives in `releases/windows-student-pilot-1` and `releases/windows-student-pilot-2` are inputs for compatibility tests against earlier student kits.

## Run the Windows student checks

These tests exercise delivery to a fresh user, all four subject demos, chat, source pages and review. They use temporary student workspaces and a simulated model connection. Distribution tests start a separate Python process to reproduce the recipient environment. The base interpreter must therefore also have the student dependencies. A Windows developer can create the virtual environment from the Python runtime supplied with Codex.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_student_distribution.py tests/test_cross_discipline_demo.py tests/test_student_study_window.py tests/test_study_host.py tests/test_study_reader.py tests/test_study_review.py tests/test_student_languages.py tests/test_exam_outlook_chat.py tests/test_course_reader.py tests/test_study_links.py
```

To repeat the English browser test, use Node.js with `playwright-core` available and Microsoft Edge installed. Pass the test Python and an extracted student kit. The test runs the shipped application with a temporary student profile and a simulated Codex response, then checks two turns, the cited page, review, file import, language switching and mobile navigation.

```powershell
Expand-Archive .\releases\v3.1.5\ExamSage-Study-Windows.zip .\dist\student
node tests/run_studio_language_check.cjs .\.venv\Scripts\python.exe .\dist\student
```

## Build and verify the Mac kit

Run `python tools/build_student_kit.py --platform macos dist/ExamSage-Study-macOS.zip` from this directory. The ZIP contains a self-contained `ExamSage.app`, four optional command launchers and both student guides. Its installation manifest pins the CPython distributions for both architectures and all course library wheels by SHA-256. The launcher prepares a private, reusable runtime on first use.

On a Mac with the development dependencies, unzip the archive into a new folder and run `python tests/macos_recipient_smoke.py "/path/to/extracted kit"`. This exercises first launch, importing a course, reopening the service and reading a source page through the generated plugin, using a disposable home directory. The release workflow also tests the browser UI with a simulated Codex connection on Apple silicon and Intel. [Mac release workflow](../.github/workflows/macos-student.yml)

## Further reading

[Data and retrieval architecture](docs/architecture.md) · [Browser course import](docs/browser-course-import.md) · [Portable study files](docs/portable-study.md) · [Source-linked review notes](docs/source-review-notes.md) · [HTTP course service](docs/course-mcp-http.md)
