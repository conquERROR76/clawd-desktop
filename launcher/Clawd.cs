// Clawd launcher: starts the Clawd desktop pets (or refreshes them if they
// are already running). It only finds Python and clawd.py and starts them.
using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("Clawd")]
[assembly: AssemblyProduct("Clawd")]
[assembly: AssemblyDescription("Clawd masaüstü maskotlarını açar / yeniler")]
[assembly: AssemblyVersion("1.0.0.0")]

static class Program
{
    static string FindScript()
    {
        string here = AppDomain.CurrentDomain.BaseDirectory;
        string home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        string[] tries = {
            Path.Combine(here, "clawd.py"),
            Path.Combine(here, "clawd", "clawd.py"),
            Path.Combine(here, "..", "clawd.py"),
            Path.Combine(home, "Desktop", "claudelocal", "clawd", "clawd.py"),
        };
        return tries.Select(Path.GetFullPath).FirstOrDefault(File.Exists);
    }

    static string FindPythonw()
    {
        string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        string root = Path.Combine(local, "Programs", "Python");
        if (Directory.Exists(root))
        {
            var found = Directory.GetDirectories(root, "Python3*")
                .OrderByDescending(d => d.Length).ThenByDescending(d => d)
                .Select(d => Path.Combine(d, "pythonw.exe")).FirstOrDefault(File.Exists);
            if (found != null) return found;
        }
        foreach (string dir in (Environment.GetEnvironmentVariable("PATH") ?? "").Split(';'))
        {
            try
            {
                string p = Path.Combine(dir.Trim(), "pythonw.exe");
                if (File.Exists(p) && !p.Contains("WindowsApps")) return p;
            }
            catch { }
        }
        return null;
    }

    [STAThread]
    static void Main()
    {
        string script = FindScript();
        string py = FindPythonw();
        if (script == null || py == null)
        {
            MessageBox.Show(script == null
                ? "clawd.py bulunamadı.\nBeklenen yer: Masaüstü\\claudelocal\\clawd\\clawd.py"
                : "Python bulunamadı. python.org'dan Python 3.12 kurulunca Clawd çalışır.",
                "Clawd", MessageBoxButtons.OK, MessageBoxIcon.Information);
            return;
        }
        var psi = new ProcessStartInfo(py, "-I \"" + script + "\" --ac")
        {
            UseShellExecute = false,
            CreateNoWindow = true,
            WorkingDirectory = Path.GetDirectoryName(script),
        };
        Process.Start(psi);
    }
}
