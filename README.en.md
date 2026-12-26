<img src="assets/examsage.png" width="64" height="64" alt="ExamSage owl">

# ExamSage V2 student guide

[Windows 3.1.5 public beta](https://raw.githubusercontent.com/LucasGuoyl/ExamSageV2/main/examsage-v2/releases/v3.1.5/ExamSage-Study-Windows.zip) · [Mac 3.1.5 public beta](#open-the-app-on-mac) · [Import a course](#import-a-past-paper-with-the-materials-needed-to-check-it) · [Troubleshooting](#troubleshooting)

## Open the app on Windows

1. Open the official Codex desktop app on Windows and sign in with ChatGPT. Keep Microsoft Edge installed. ExamSage uses the runtime supplied with Codex. You need an internet connection and available Codex usage for new answers. No model API key is required.
2. [Download the Windows 3.1.5 public beta](https://raw.githubusercontent.com/LucasGuoyl/ExamSageV2/main/examsage-v2/releases/v3.1.5/ExamSage-Study-Windows.zip). Save `ExamSage-Study-Windows.zip` and [check its SHA-256](#verify-the-windows-download). This beta is unsigned. Follow your institution’s software policy if Windows blocks it.
3. Right-click the ZIP in File Explorer, select **Extract All** and choose a writable folder. Keep the complete folder together. Look for the purple owl on `ExamSage.exe`. To add a shortcut, right-click it and choose **Show more options → Send to → Desktop (create shortcut)**. If you are upgrading, point your shortcut to the new folder.
4. Open **`ExamSage.exe`** in the extracted folder. It opens **Study workspace** in an Edge window. If the title reads **押题宝 · 学习空间**, choose **English** at the bottom of the sidebar. In a narrow window, open the menu at the top left to see the sidebar.
5. Choose **Import materials** to study your own files, or use **Try the spring lesson** for a two-page introduction. Reopening the same EXE brings the active window forward. Before switching from a previous version, save any unsent text and close the old window.

### Verify the Windows download

Open the folder containing the downloaded ZIP in File Explorer. Type `powershell` in the address bar, press Enter and run this command.

```powershell
Get-FileHash -LiteralPath '.\ExamSage-Study-Windows.zip' -Algorithm SHA256
```

Compare the entire hash with [SHA256SUMS.txt](examsage-v2/releases/v3.1.5/SHA256SUMS.txt). Uppercase and lowercase letters are equivalent. If they differ, leave the file unopened and download the ZIP again from the link above.

## Open the app on Mac

1. Sign in through the Codex view in the ChatGPT desktop app, or install the official Codex CLI and choose **Sign in with ChatGPT**. The CLI is also an option on Intel Macs. Save the ZIP in Downloads. Both architectures use the same ExamSage ZIP and require macOS 13 or later. [Download the Mac student kit](https://raw.githubusercontent.com/LucasGuoyl/ExamSageV2/main/examsage-v2/releases/v3.1.5/ExamSage-Study-macOS.zip) · [Desktop requirements](https://help.openai.com/en/articles/9275200) · [Codex CLI setup](https://developers.openai.com/codex/cli)
2. In Terminal, run `shasum -a 256 ~/Downloads/ExamSage-Study-macOS.zip` and compare the result with the Mac line in [SHA256SUMS.txt](examsage-v2/releases/v3.1.5/SHA256SUMS.txt). Extract the ZIP and open **ExamSage.app** with the purple owl. You can move the app to Applications. This beta is unsigned and unnotarized. If your Mac blocks it, check the source and follow your device policy.
3. Allow several minutes for the first download of Python and the course libraries. Your default browser opens the study window. Choose the spring lesson or import a course and use **⌘+Enter** to send. To see setup progress, run **Start ExamSage.command** for English or **开始学习.command** for Chinese alongside the app. Only these launchers need a Terminal window. Keep it open while studying and press **Control+C** there to stop. [Mac startup instructions](examsage-v2/student_kit/MAC-START-HERE.txt)

## Try a question and a follow-up

Choose **Try the spring lesson** on the welcome screen or **Spring lesson** in the Windows sidebar. Paste the following question. Press **⌘+Enter** on Mac or **Ctrl+Enter** on Windows to send, or click the send arrow. **Enter** starts a new line.

> What is the spring’s extension under the original load? Cite the page with the assumptions and the page with the calculation.

Open **Compare sources** beside the calculation and select a source card. Look for two different pieces of evidence in `lesson.txt`.

- **Page 1 gives the conditions.** The spring is in static equilibrium within its linear elastic range. Its stiffness is 200 N/m and the applied force is 10 N. These conditions tell you when the calculation is valid.
- **Page 2 gives the derivation.** The restoring force is `−kx`. Balancing it against the applied force gives `x = F/k = 10/200 = 0.05 m`. The units reduce to metres.

In the same conversation, ask “Keep the stiffness and assumptions from before. What happens if the force increases to 20 N?” Page 2 also gives the new extension, **0.10 m**. This follow-up lets you check whether the answer carried forward the right assumptions and changed only the load.

## Import a past paper with the materials needed to check it

Choose **Import materials** in the sidebar or click the paperclip beside the question box. On the welcome screen you can also select **Import my materials**. Enter **Course name** and **Subject**. Choose the files for one course together. For a first practice session, select a question paper, its matching answer key if you have it, and one lecture or handbook covering the topic. Each import accepts **1–24 files totalling up to 64 MiB**. The supported extensions are `.pdf`, `.pptx`, `.txt` and `.md`.

| File you have | Material type to choose | Detail worth recording |
| --- | --- | --- |
| The paper sat by students | **Past paper** | Enter the sitting year if known. |
| The published solutions or marking scheme | **Answer key** | Use the year of the corresponding paper when known. Keep the question number and subpart visible in the source. |
| A practice paper written for revision | **Mock exam** | Enter its year if known. This label keeps it distinct from a past sitting. |
| Lecture slides, teaching notes or a handbook | **Lecture notes** | Include pages explaining the assumptions, terminology or rule used by the question. |
| Additional material outside these roles | **Other** | A descriptive filename will help you recognise it in a citation. |

Leave uncertain years blank. Choose **Import and start studying**. On Windows, open **Study & practice**, expand **Course files** and select a filename to check the text against the original page. If you imported a PDF or slide deck, check a second page too. To add another course, run a separate import. Use **My courses** to switch back.

To practise without seeing the solution immediately, try this question.

> Give me one multiple-choice question from the past paper I imported. Wait for my answer. After I reply, explain each option. Give the filename and page for the question, any official answer you find, and the handbook rule that supports the explanation.

After choosing an option, send your letter and your reason. If there is no official key in your course, ask which parts of the explanation can be inferred from the handbook and which remain unverified.

## Trace one claim through the paper and the lecture

1. Pick one statement to check, such as “option B follows from this definition.” Select **Compare sources** beside that point. Use **Sources for this question** when you want the references across the whole answer.
2. Read the card label. **Cited in the answer** means the answer used that page. **Related material** identifies another page worth checking. A shared term can connect two passages even when their assumptions differ.
3. Open the paper page and check the exact question and subpart. For a question such as 2(b), read the start of question 2 as well. Then open the key or lecture page and check whether it supports the specific option, formula or rule.
4. Use the filename and **file page** to find the same passage in your own copy. Page numbering starts at the first page of the file, including any cover. A printed footer can show a different number. For charts or equations, choose **View page image** when available and zoom in. If the figure is unreadable, treat that part of the conclusion as unresolved.

On Windows, **Alt+R** opens the source reader and **Alt+Q** returns to the question box. The on-screen source controls work on both platforms. A useful follow-up when the matching lecture page is ambiguous is “Quote the words connecting this rule to question 2(b). Which condition, if any, still needs to be checked?”

## Use past papers to choose what to practise

Give one target year and identify the evidence you want. For example, “Which top 3 topics should I prioritize for the 2027 exam? Give the exam years, question numbers and source pages.” Replace 2027 with the sitting you are studying for. Open one cited question to see what skill it actually tests.

For a historical check, add “Use only sources available before the exam.” This stricter analysis needs evidence of when materials were available. A paper’s cover year alone cannot establish that date. If the result is sparse, ask which papers or questions could not be classified. Topic frequencies describe the available past papers. They provide neither an official syllabus nor the probability that a topic will appear next year.

## Continue tomorrow

On a source page you want to remember, choose **Add to course review**. The next time you open ExamSage under the same computer account, select the course and open **Course review**.

1. Open the saved page from **To review**. Try retrieving the answer from memory. For the spring, explain why force divided by stiffness has units of length.
2. Select **Reveal source page** and compare the original with what you recalled. You can edit the question you want to see next time.
3. Choose **Practise again** or **Mark as learned**. You can revisit learned pages under **Learned**. The saved page, review question and self-assessment persist. Text typed into the recall box lasts for that card session.

To continue the original discussion instead, open the earlier conversation from the sidebar and send your follow-up there.

## Troubleshooting

| What you see | What to do |
| --- | --- |
| You see the repository files or only a BAT launcher | Download the [Windows beta ZIP](https://raw.githubusercontent.com/LucasGuoyl/ExamSageV2/main/examsage-v2/releases/v3.1.5/ExamSage-Study-Windows.zip), extract it, then open `ExamSage.exe` in that folder. |
| You cannot see **Import materials** | Open the sidebar menu or use the paperclip next to the question box. In Chinese, the sidebar button reads **导入课件**. |
| The import form stays open | Check the message above the submit button. Fill in both fields and verify the file types, number of files and total size. Select the corrected files and submit again. |
| The launcher cannot find the student kit or runtime | Extract the entire ZIP, then launch from the extracted folder. On Windows, check the Codex desktop installation. On Mac, retry the first launch with internet access to GitHub and PyPI. |
| An older study window is using the workspace | Close the older window, allow up to ten minutes for its local service to exit, then reopen the launcher for your platform. |
| A course opens but a new answer cannot start | Check your internet connection, your ChatGPT sign-in in Codex and the account’s available Codex allowance. The model request stops if included usage cannot be verified or has been exhausted. |
| The result links to a lecture but you wanted a past-paper question | Check the selected course, confirm that the paper was included and labelled **Past paper**, and ask again with its year and exact question or subquestion number. |
| The file page differs from a printed number, or a formula looks incomplete | Use the filename and file-page count to locate the passage. Open **View page image** when offered. If needed, compare the same page in the original PDF or slides. |
| Yesterday’s saved page seems missing | Reopen the same computer account and course. Check both **To review** and **Learned**. Previous chat messages are in the conversation sidebar. |

## Your account and files

Imported courses, conversations and review progress live under `~/Library/Application Support/ExamSage/student-workspaces` on Mac and `%LOCALAPPDATA%\ExamSage\student-workspaces` on Windows. People sharing an operating-system login share that student space. When you send a question, the Codex host sends the question, relevant conversation context and retrieved course excerpts to ChatGPT. Use materials you are authorised to study this way.

For offline reading, the **Import Course Files** launcher gives you a local reader address after a successful import. Open that address to inspect the imported material. Generating a new model answer requires the signed-in Codex connection.

## Optional course tools inside Codex

The main study window opens directly from **ExamSage.app** on Mac or **ExamSage.exe** on Windows. You can skip plugin registration for normal study. To ask questions in a native Codex chat, follow the steps below. On Mac, keep the command launchers next to the app when running them.

1. Run **Register Student Plugins.command** on Mac or **Register Student Plugins.bat** on Windows. In the Codex plugin directory, open **ExamSage Student**, then install and enable **ExamSage · My courses** and **ExamSage · Four subject demos**. Fully exit and reopen Codex if the tools do not appear.
2. Use **Import Course Files.command** on Mac or **Import Course Files.bat** on Windows to add your own course through the file picker. For the demo plugin, choose among physics, mathematics, literature and history. [Demo lessons and suggested questions](examsage-v2/examples/course-packs/README.md)
3. In a Codex chat with the course tools enabled, ask “List the courses available to me.” Choose one, then ask for a passage by filename and page.

Windows registers the plugins in the extracted folder, so keep that folder in place. Mac registration uses a separate copy under `~/Library/Application Support/ExamSage/plugin-kits`. You can move the Mac app after registration.

[Repository home](README.md) · [Developer and build instructions](examsage-v2/README.md) · [Windows release checks](https://github.com/LucasGuoyl/ExamSageV2/actions/workflows/student-release.yml) · [Mac release checks](https://github.com/LucasGuoyl/ExamSageV2/actions/workflows/macos-student.yml)
