// Quick Delog.exe - mo app: bat server nen (pythonw) neu chua chay, roi mo trinh duyet.
using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Threading;
using System.Windows.Forms;
using System.Reflection;

[assembly: AssemblyTitle("Quick Delog")]
[assembly: AssemblyProduct("Quick Delog")]
[assembly: AssemblyCompany("Media Thai Binh")]
[assembly: AssemblyFileVersion("0.9.0.0")]
[assembly: AssemblyInformationalVersion("Ver Beta")]

static class Launcher {
    const string URL = "http://127.0.0.1:8787/";

    static bool Up() {
        try {
            var r = (HttpWebRequest)WebRequest.Create(URL + "api/info");
            r.Timeout = 1500; r.Proxy = null;
            using (var resp = (HttpWebResponse)r.GetResponse()) return resp.StatusCode == HttpStatusCode.OK;
        } catch { return false; }
    }

    [STAThread]
    static void Main() {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        if (!Up()) {
            string py = Path.Combine(root, "python", "pythonw.exe");
            if (!File.Exists(py)) {
                MessageBox.Show("Thiếu thư mục python trong " + root + "\nHãy cài lại Quick Delog.", "Quick Delog", MessageBoxButtons.OK, MessageBoxIcon.Error);
                return;
            }
            var psi = new ProcessStartInfo(py, "-m app.launch") { WorkingDirectory = root, UseShellExecute = false, CreateNoWindow = true };
            Process.Start(psi);
            var t0 = DateTime.Now;
            while (!Up()) {
                if ((DateTime.Now - t0).TotalSeconds > 60) {
                    MessageBox.Show("Quick Delog không khởi động được.\nXem nhật ký: " + Path.Combine(root, "logs", "server.log") +
                                    "\n\n(Có thể cổng 8787 đang bị ứng dụng khác dùng.)", "Quick Delog", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    return;
                }
                Thread.Sleep(400);
            }
        }
        Process.Start(URL);
    }
}
