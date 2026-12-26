// Compile only with tools/build_windows_student_app.py. No shell or registry writes.
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Windows.Forms;

[assembly: AssemblyTitle("ExamSage")]
[assembly: AssemblyProduct("ExamSage Student")]
[assembly: AssemblyVersion("3.1.5.0")]

internal static class StudentApp
{
    private const string EntrySHA256 = "__ENTRY_SHA256__";

    private static bool Intact(string entry)
    {
        var file = new FileInfo(entry);
        if (!file.Exists || (file.Attributes & FileAttributes.ReparsePoint) != 0 || file.Length > 65536)
            return false;
        using (var input = file.OpenRead())
        using (var hash = SHA256.Create())
            return BitConverter.ToString(hash.ComputeHash(input)).Replace("-", "") == EntrySHA256;
    }

    [STAThread]
    private static int Main(string[] args)
    {
        bool check = args.Length == 1 && args[0] == "--check";
        if (!check && args.Length != 0) return 2;
        string help = "Extract the entire ZIP before opening ExamSage.exe.\n请先完整解压，再双击 ExamSage.exe。";
        try
        {
            string root = AppDomain.CurrentDomain.BaseDirectory;
            string entry = Path.Combine(root, "desktop.pyw");
            if (!Intact(entry)) throw new InvalidDataException();
            help = "The Codex desktop runtime was not found. Open Codex and sign in with ChatGPT.\n"
                + "未找到 Codex 桌面运行环境。请先打开 Codex 并使用 ChatGPT 登录。";
            string home = Environment.GetEnvironmentVariable("USERPROFILE");
            if (String.IsNullOrEmpty(home) || !Path.IsPathRooted(home)) throw new DirectoryNotFoundException();
            string runtime = Path.Combine(home, @".cache\codex-runtimes\codex-primary-runtime\dependencies\python\pythonw.exe");
            if (!File.Exists(runtime)) throw new FileNotFoundException();
            var start = new ProcessStartInfo(runtime, "-I -B -X utf8 \"" + entry + "\"" + (check ? " --check" : ""));
            start.UseShellExecute = false;
            start.CreateNoWindow = true;
            start.WorkingDirectory = root;
            start.EnvironmentVariables.Clear();
            foreach (string key in new string[] { "SystemRoot", "WINDIR", "PATH", "COMSPEC", "TEMP", "TMP",
                        "USERPROFILE", "LOCALAPPDATA", "APPDATA", "HOMEDRIVE", "HOMEPATH",
                        "ProgramFiles", "ProgramFiles(x86)", "ProgramData" })
            {
                string val = Environment.GetEnvironmentVariable(key);
                if (!String.IsNullOrEmpty(val)) start.EnvironmentVariables[key] = val;
            }
            using (var app = Process.Start(start))
            {
                if (app == null) throw new InvalidOperationException();
                if (check) return app.WaitForExit(30000) ? app.ExitCode : 3;
                return 0;
            }
        }
        catch (Exception)
        {
            if (!check) MessageBox.Show(help, "ExamSage · 押题宝", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
