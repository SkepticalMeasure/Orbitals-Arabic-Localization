using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("Orbitals Arabic Installer")]
[assembly: AssemblyDescription("Arabic localization installer for Orbitals (Liftoff & SteelTemple ORBIT)")]
[assembly: AssemblyProduct("Orbitals Arabic")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

internal static class Program
{
    [STAThread]
    private static int Main(string[] args)
    {
        if (args.Length >= 2 && string.Equals(args[0], "--extract-only", StringComparison.OrdinalIgnoreCase))
        {
            string outDir = Path.GetFullPath(args[1]);
            Directory.CreateDirectory(outDir);
            ExtractPayload(outDir);
            return 0;
        }

        string tempDir = Path.Combine(Path.GetTempPath(), "OrbitalsArabic-Setup-" + Guid.NewGuid().ToString("N"));
        try
        {
            Directory.CreateDirectory(tempDir);
            ExtractPayload(tempDir);

            string guiScript = FindGuiScript(tempDir);
            if (guiScript == null)
            {
                MessageBox.Show(
                    "فشل استخراج ملفات المثبّت.\n\nFailed to extract installer files.",
                    "Orbitals Arabic",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
                return 5;
            }

            string psArgs = "-NoProfile -STA -WindowStyle Hidden -ExecutionPolicy Bypass -File \"" + guiScript + "\"";
            if (args.Length >= 1 && !string.IsNullOrWhiteSpace(args[0]))
            {
                psArgs += " -Game \"" + args[0].Trim().Trim('"') + "\"";
            }

            var psi = new ProcessStartInfo
            {
                FileName = "powershell.exe",
                Arguments = psArgs,
                WorkingDirectory = Path.GetDirectoryName(guiScript),
                UseShellExecute = false,
                CreateNoWindow = true,
            };

            using (var proc = Process.Start(psi))
            {
                if (proc != null)
                {
                    proc.WaitForExit();
                    return proc.ExitCode;
                }
            }
            return 0;
        }
        catch (Exception ex)
        {
            MessageBox.Show(
                "حدث خطأ أثناء تشغيل المثبّت:\n" + ex.Message + "\n\nFailed to start installer.",
                "Orbitals Arabic",
                MessageBoxButtons.OK,
                MessageBoxIcon.Error
            );
            return 1;
        }
        finally
        {
            try
            {
                if (Directory.Exists(tempDir))
                    Directory.Delete(tempDir, true);
            }
            catch
            {
                // Best-effort cleanup
            }
        }
    }

    private static void ExtractPayload(string targetDir)
    {
        var asm = Assembly.GetExecutingAssembly();
        using (Stream res = asm.GetManifestResourceStream("Orbitals-Arabic.zip"))
        {
            if (res == null)
                throw new InvalidOperationException("Embedded payload missing.");
            string zipPath = Path.Combine(targetDir, "_payload.zip");
            using (var fs = File.Create(zipPath))
            {
                res.CopyTo(fs);
            }
            try
            {
                ZipFile.ExtractToDirectory(zipPath, targetDir);
            }
            finally
            {
                try { File.Delete(zipPath); } catch { }
            }
        }
    }

    private static string FindGuiScript(string root)
    {
        string direct = Path.Combine(root, "gui.ps1");
        if (File.Exists(direct)) return direct;
        foreach (string path in Directory.GetFiles(root, "gui.ps1", SearchOption.AllDirectories))
            return path;
        return null;
    }
}
