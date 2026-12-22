// Setup.exe - bo cai Quick Delog (khong can quyen admin). Goi app nam trong resource "payload.zip".
// Chay im lang: Setup.exe /S /D=<thu muc> [/NOSHORTCUT]
using System;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Cài đặt Quick Delog")]
[assembly: AssemblyProduct("Quick Delog")]
[assembly: AssemblyCompany("Media Thai Binh")]
[assembly: AssemblyFileVersion("0.9.0.0")]
[assembly: AssemblyInformationalVersion("Ver Beta")]

static class Setup {
    const string APP = "Quick Delog", EXE = "Quick Delog.exe";
    static readonly Color RED = Color.FromArgb(163, 30, 40);

    static string DefaultDir() {
        // proxy + du an luu trong thu muc cai -> uu tien o D: neu co
        try {
            var d = new DriveInfo("D");
            if (d.IsReady && d.DriveType == DriveType.Fixed) return @"D:\QuickDelog";
        } catch { }
        return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "QuickDelog");
    }

    static void StopRunning() {
        try {
            var r = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8787/api/quit");
            r.Method = "POST"; r.ContentType = "application/json"; r.Timeout = 2000; r.Proxy = null;
            using (var s = r.GetRequestStream()) s.Write(new byte[] { 123, 125 }, 0, 2);
            r.GetResponse().Close();
            Thread.Sleep(1500);
        } catch { }
    }

    static void Install(string dir, bool shortcuts, Action<int, string> report) {
        Directory.CreateDirectory(dir);
        StopRunning();
        // xoa code cu (giu projects/, app_settings.json, luts/, logs/)
        foreach (var sub in new[] { "app", "python", "ffmpeg" }) {
            var p = Path.Combine(dir, sub);
            if (Directory.Exists(p)) { report(0, "Xóa bản cũ: " + sub); Directory.Delete(p, true); }
        }
        using (var st = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))
        using (var zip = new ZipArchive(st, ZipArchiveMode.Read)) {
            var entries = zip.Entries.ToList();
            for (int i = 0; i < entries.Count; i++) {
                var e = entries[i];
                var dest = Path.GetFullPath(Path.Combine(dir, e.FullName));
                if (!dest.StartsWith(Path.GetFullPath(dir), StringComparison.OrdinalIgnoreCase)) continue;
                if (e.FullName.EndsWith("/")) { Directory.CreateDirectory(dest); continue; }
                Directory.CreateDirectory(Path.GetDirectoryName(dest));
                e.ExtractToFile(dest, true);
                if (i % 50 == 0 || i == entries.Count - 1) report((i + 1) * 100 / entries.Count, e.FullName);
            }
        }
        Directory.CreateDirectory(Path.Combine(dir, "projects"));
        Directory.CreateDirectory(Path.Combine(dir, "luts"));
        if (shortcuts) {
            string target = Path.Combine(dir, EXE);
            Shortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), APP + ".lnk"), target, dir);
            string menu = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), APP);
            Directory.CreateDirectory(menu);
            Shortcut(Path.Combine(menu, APP + ".lnk"), target, dir);
            Shortcut(Path.Combine(menu, "Gỡ cài đặt Quick Delog.lnk"), Path.Combine(dir, "Go cai dat.bat"), dir);
        }
        report(100, "Xong");
    }

    static void Shortcut(string lnk, string target, string workdir) {
        var t = Type.GetTypeFromProgID("WScript.Shell");
        object sh = Activator.CreateInstance(t);
        object sc = t.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, sh, new object[] { lnk });
        var st = sc.GetType();
        st.InvokeMember("TargetPath", BindingFlags.SetProperty, null, sc, new object[] { target });
        st.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, sc, new object[] { workdir });
        st.InvokeMember("IconLocation", BindingFlags.SetProperty, null, sc, new object[] { Path.Combine(workdir, EXE) + ",0" });
        st.InvokeMember("Description", BindingFlags.SetProperty, null, sc, new object[] { "Quick Delog - Media Thai Binh" });
        st.InvokeMember("Save", BindingFlags.InvokeMethod, null, sc, null);
    }

    [STAThread]
    static int Main(string[] args) {
        if (args.Any(a => a.Equals("/S", StringComparison.OrdinalIgnoreCase))) {
            string d = args.Where(a => a.StartsWith("/D=", StringComparison.OrdinalIgnoreCase)).Select(a => a.Substring(3)).FirstOrDefault() ?? DefaultDir();
            bool sc = !args.Any(a => a.Equals("/NOSHORTCUT", StringComparison.OrdinalIgnoreCase));
            try { Install(d, sc, (p, m) => Console.WriteLine(p + "% " + m)); return 0; }
            catch (Exception ex) { Console.Error.WriteLine(ex); return 1; }
        }
        Application.EnableVisualStyles();
        Application.Run(new SetupForm());
        return 0;
    }

    class SetupForm : Form {
        TextBox path = new TextBox();
        Button browse = new Button(), go = new Button();
        CheckBox desk = new CheckBox(), open = new CheckBox();
        ProgressBar bar = new ProgressBar();
        Label status = new Label();
        bool done;

        public SetupForm() {
            Text = "Cài đặt Quick Delog — Ver Beta";
            Font = new Font("Segoe UI", 9.5f);
            FormBorderStyle = FormBorderStyle.FixedDialog; MaximizeBox = false;
            ClientSize = new Size(520, 330); StartPosition = FormStartPosition.CenterScreen;
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }

            var head = new Panel { Dock = DockStyle.Top, Height = 78, BackColor = RED };
            head.Controls.Add(new Label { Text = "Quick Delog", ForeColor = Color.White, Font = new Font("Segoe UI", 18f, FontStyle.Bold), Location = new Point(18, 10), AutoSize = true });
            head.Controls.Add(new Label { Text = "Ver Beta  ·  BY MEDIA THÁI BÌNH", ForeColor = Color.FromArgb(255, 220, 222), Location = new Point(21, 50), AutoSize = true });
            Controls.Add(head);

            Controls.Add(new Label { Text = "Thư mục cài đặt (proxy và dự án cũng lưu ở đây — nên chọn ổ còn trống nhiều):", Location = new Point(18, 94), Size = new Size(490, 20) });
            path.Text = DefaultDir(); path.Location = new Point(18, 118); path.Size = new Size(395, 26);
            browse.Text = "Chọn…"; browse.Location = new Point(420, 116); browse.Size = new Size(82, 28);
            browse.Click += (s, e) => {
                using (var f = new FolderBrowserDialog { Description = "Chọn thư mục cài Quick Delog" })
                    if (f.ShowDialog() == DialogResult.OK) path.Text = Path.Combine(f.SelectedPath, "QuickDelog");
            };
            desk.Text = "Tạo biểu tượng ngoài Desktop và Start Menu"; desk.Checked = true; desk.Location = new Point(18, 156); desk.AutoSize = true;
            open.Text = "Mở Quick Delog sau khi cài"; open.Checked = true; open.Location = new Point(18, 182); open.AutoSize = true;
            bar.Location = new Point(18, 220); bar.Size = new Size(484, 18);
            status.Location = new Point(18, 244); status.Size = new Size(484, 36); status.ForeColor = Color.DimGray;
            status.Text = "Đã gồm sẵn Python và ffmpeg — không cần cài thêm gì. Không cần quyền Administrator.";
            go.Text = "Cài đặt"; go.Location = new Point(392, 284); go.Size = new Size(110, 34);
            go.BackColor = RED; go.ForeColor = Color.White; go.FlatStyle = FlatStyle.Flat;
            go.Click += (s, e) => { if (done) Close(); else Run(); };
            Controls.AddRange(new Control[] { path, browse, desk, open, bar, status, go });
            AcceptButton = go;
        }

        void Run() {
            string dir = path.Text.Trim();
            if (dir.Length < 4) return;
            go.Enabled = browse.Enabled = path.Enabled = false;
            bool sc = desk.Checked, op = open.Checked;
            var th = new Thread(() => {
                try {
                    Install(dir, sc, (p, m) => BeginInvoke((Action)(() => { bar.Value = Math.Min(100, p); status.Text = m; })));
                    BeginInvoke((Action)(() => {
                        status.Text = "Đã cài xong tại " + dir;
                        go.Text = "Đóng"; go.Enabled = true; done = true;
                        if (op) System.Diagnostics.Process.Start(Path.Combine(dir, EXE));
                    }));
                } catch (Exception ex) {
                    BeginInvoke((Action)(() => {
                        MessageBox.Show("Cài đặt lỗi:\n" + ex.Message, "Quick Delog", MessageBoxButtons.OK, MessageBoxIcon.Error);
                        go.Enabled = browse.Enabled = path.Enabled = true;
                    }));
                }
            });
            th.IsBackground = true; th.Start();
        }
    }
}
