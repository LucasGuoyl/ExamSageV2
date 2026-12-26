<img src="assets/examsage.png" width="88" height="88" alt="ExamSage owl">

# ExamSage V2

Study from your own lecture notes, past papers and answer keys. Ask about a question, open the page behind each claim and save the passages you want to revisit.

**[Windows 3.1.5 ZIP](https://raw.githubusercontent.com/LucasGuoyl/ExamSageV2/main/examsage-v2/releases/v3.1.5/ExamSage-Study-Windows.zip)** · **[Mac 3.1.5 ZIP for Apple silicon and Intel](https://raw.githubusercontent.com/LucasGuoyl/ExamSageV2/main/examsage-v2/releases/v3.1.5/ExamSage-Study-macOS.zip)** · [Checksums](examsage-v2/releases/v3.1.5/SHA256SUMS.txt) · [Student guide](README.en.md)

**What’s new in 3.1.5** · Look for the purple owl on `ExamSage.exe` or `ExamSage.app`, in the sidebar and on the welcome screen. Both editions include sample lessons and let you import your own courses.

## Start on Windows

You need Microsoft Edge and the official Codex desktop app on Windows. Open Codex and sign in with your ChatGPT account. Model answers require internet access and available Codex usage on your plan. No API key or plugin setup is required.

1. **Download the [Windows beta ZIP](https://raw.githubusercontent.com/LucasGuoyl/ExamSageV2/main/examsage-v2/releases/v3.1.5/ExamSage-Study-Windows.zip).** Choose `ExamSage-Study-Windows.zip`. GitHub’s **Code → Download ZIP** gives you the entire source repository.
2. **Extract the app.** In File Explorer, right-click the ZIP, choose **Extract All** and select a folder where you can save files.
3. **Open `ExamSage.exe`** inside the extracted folder. Look for **Study workspace**. If you see **押题宝 · 学习空间**, choose **English** at the bottom of the sidebar. You can change the language again after reopening.
4. **Make a shortcut** if you want one-click access next time. Right-click `ExamSage.exe` and choose **Show more options → Send to → Desktop (create shortcut)**. Leave the EXE and the other files together in the extracted folder.

The beta executable is unsigned. [Verify the ZIP](README.en.md#verify-the-windows-download) before opening it and follow your institution’s software policy. For 3.1.5, use `ExamSage.exe` in the extracted beta folder. The BAT shortcut at the root of the source repository opens the earlier pilot.

## Import your first course

1. Click **Import materials** in the sidebar, **Import my materials** on the welcome screen or the paperclip next to the question box.
2. Fill in **Course name** and **Subject**. For example, use *Mechanics I* and *Physics*.
3. Choose the files for one course together. Each import accepts **1–24 files, up to 64 MiB total**, in PDF, PowerPoint (`.pptx`), plain text (`.txt`) or Markdown (`.md`) format.
4. Set each file’s role. For example, mark your slides **Lecture notes**, your exam **Past paper** and its solutions **Answer key**. Use **Mock exam** for practice papers and **Other** for supporting material. Enter the exam year when known.
5. Select **Import and start studying**. Check the course name at the top. Open **Study & practice**, expand **Course files** and select a filename to read a source page. To ask a question, type it at the bottom and press **Ctrl+Enter**.

To add another course, repeat the import with its own files. Switch between courses under **My courses**. If you have no files handy, choose **Try the spring lesson** or **Explore subjects**.

## Try a question you can check yourself

> What is the spring’s extension under the original load? Show the calculation and cite the page that gives the assumptions.

Send the question with **⌘+Enter** on Mac or **Ctrl+Enter** on Windows. Choose **Compare sources** beside the calculation, then open the source card. The English example has just two pages, so you can judge the answer yourself.

| Look in `lesson.txt` | What you should find |
| --- | --- |
| Page 1 | The load is 10 N and the stiffness is 200 N/m. The spring is in static equilibrium within its linear elastic range. |
| Page 2 | The restoring force balances the load. The extension is `x = F/k = 10/200 = 0.05 m`, or 5 cm. |

Now ask in the **same conversation**, “Keep those assumptions and change only the load to 20 N. What is the new extension?” Page 2 gives **0.10 m**. Open that page and choose **Add to course review**. The next time you launch ExamSage, choose the spring course, open **Course review**, and try the calculation from memory before selecting **Reveal source page**.

## Study your own course

| What you want to do | A question to try |
| --- | --- |
| Practise before seeing the answer | “Give me one multiple-choice question from the past paper. Wait for my answer. Then explain the options and cite the question, answer key and relevant lecture page.” |
| Find the assumption behind a solution | “For question 2(b), quote the condition inherited from the start of question 2. Which step uses it? Give the filename and page.” Replace the question number with one from your paper. |
| Plan revision from past papers | “Which topics should I prioritize for the 2027 exam? Use the earlier papers in this course. Give the years, question numbers and pages, and explain any gaps.” Replace 2027 with your target year. |

**Compare sources** shows the references for one point. **Sources for this question** collects references across the answer. A card marked **Cited in the answer** identifies a page used for that point. **Related material** is a lead you can check, such as a lecture that shares a term with an exam question. Open the original before treating it as support. A revision ranking describes the papers you supplied. Your current syllabus and examiner guidance define the scope of your exam.

## Privacy and feedback

Courses, chats and review progress are stored under your computer account. On Windows the folder is `%LOCALAPPDATA%\ExamSage\student-workspaces`. People sharing a Windows login share this workspace. When you ask for an answer, Codex sends your question, relevant conversation context and retrieved excerpts to ChatGPT. Only import materials you have permission to use this way.

If you [report a problem](https://github.com/LucasGuoyl/ExamSageV2/issues), include the kit version, your operating system and the steps to reproduce it using an example. Leave out personal details, course files, chat history and account information.

## Start on Mac

1. Sign in to Codex with your ChatGPT account. Use the Codex view in the ChatGPT desktop app on a supported Mac, or sign in through the official Codex CLI. Intel Mac users can use the Intel CLI build. [Download the Mac student ZIP](https://raw.githubusercontent.com/LucasGuoyl/ExamSageV2/main/examsage-v2/releases/v3.1.5/ExamSage-Study-macOS.zip) and double-click it in Finder. The ExamSage runtime supports macOS 13 or later on both architectures. [Codex CLI setup](https://developers.openai.com/codex/cli)
2. Extract the ZIP in Finder on macOS 13 or later and double-click **ExamSage.app**. The first launch downloads and verifies a private Python runtime and course libraries. For startup progress, open **Start ExamSage.command** or **开始学习.command** in the same folder as the app. The beta is unsigned and unnotarized. [Verify your download](README.en.md#open-the-app-on-mac) and follow your device policy.
3. Your default browser opens ExamSage. Choose **Try the spring lesson** or **Import materials**. Your courses and review history stay under your macOS user account. New answers use your available Codex allowance. [Mac startup and storage guide](examsage-v2/student_kit/MAC-START-HERE.txt)

## More help

- [Student guide](README.en.md) · [Troubleshooting](README.en.md#troubleshooting) · [Example materials and credits](examsage-v2/examples/course-packs/README.md)
- [Developer guide](examsage-v2/README.md) · [Windows release checks](https://github.com/LucasGuoyl/ExamSageV2/actions/workflows/student-release.yml) · [Mac release checks](https://github.com/LucasGuoyl/ExamSageV2/actions/workflows/macos-student.yml)

Both workflows compare the latest downloadable kits with fresh builds and exercise the shipped student interface with simulated model replies.
