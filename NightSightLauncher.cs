using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

internal static class NightSightLauncher
{
    [STAThread]
    private static int Main(string[] args)
    {
        string folder = AppDomain.CurrentDomain.BaseDirectory;
        if (!File.Exists(Path.Combine(folder, "qml_main.py")))
            folder = Path.GetFullPath(Path.Combine(folder, ".."));
        string python = Path.Combine(folder, ".venv", "Scripts", "pythonw.exe");
        string app = Path.Combine(folder, "qml_main.py");
        if (!File.Exists(app) || !File.Exists(python))
        {
            MessageBox.Show("Place this launcher beside qml_main.py in the NightSight project folder with its .venv installed.", "NightSight");
            return 1;
        }
        try
        {
            var start = new ProcessStartInfo(python, "qml_main.py" +
                (Array.IndexOf(args, "--portable") >= 0 ? " --portable" : ""));
            start.WorkingDirectory = folder;
            start.UseShellExecute = false;
            if (Process.Start(start) == null)
                throw new InvalidOperationException("Windows did not start the application.");
            return 0;
        }
        catch (Exception error)
        {
            MessageBox.Show(error.Message, "NightSight could not start");
            return 1;
        }
    }
}