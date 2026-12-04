using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;

[assembly: AssemblyTitle("Kitty Memory Leap Download Wizard")]
[assembly: AssemblyProduct("Kitty Memory Leap")]
[assembly: AssemblyFileVersion("1.4.26.0")]

internal static class WebSetup
{
    const string Repo = "Kotyarkich/Kitty-Memory-Leap";
    const string Exe = "KittyMemoryLeap.exe";
    static readonly string Folder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "KittyMemoryLeap");
    static readonly JavaScriptSerializer Json = new JavaScriptSerializer();

    [STAThread]
    static void Main()
    {
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        var form = new Form { Text = "Kitty Memory Leap Download Wizard", ClientSize = new Size(495, 252),
            FormBorderStyle = FormBorderStyle.FixedDialog, MaximizeBox = false, StartPosition = FormStartPosition.CenterScreen,
            AutoScaleMode = AutoScaleMode.Dpi, Font = new Font("Segoe UI", 9) };
        var title = new Label { Text = "Kitty Memory Leap", Font = new Font("Segoe UI", 20, FontStyle.Bold),
            AutoSize = true, Location = new Point(22, 18) };
        var description = new Label { Text = "Скачать и установить актуальную версию с GitHub",
            AutoSize = true, Location = new Point(24, 64) };
        var path = new Label { Text = Folder, AutoEllipsis = true, Size = new Size(445, 24), Location = new Point(24, 91) };
        var progress = new ProgressBar { Size = new Size(445, 16), Location = new Point(24, 153) };
        var status = new Label { AutoSize = true, Location = new Point(24, 174) };
        var install = new Button { Text = "Установить", Size = new Size(139, 31), Location = new Point(249, 207) };
        var close = new Button { Text = "Закрыть", Size = new Size(80, 31), Location = new Point(389, 207) };
        form.Controls.AddRange(new Control[] { title, description, path, progress, status, install, close });
        form.AcceptButton = install;
        close.Click += delegate { form.Close(); };
        bool installed = false;
        bool busy = false;
        form.FormClosing += delegate(object sender, FormClosingEventArgs e) { e.Cancel = busy; };
        install.Click += async delegate {
            if (installed)
            {
                Start(Path.Combine(Folder, Exe), "");
                form.Close();
                return;
            }
            busy = true;
            install.Enabled = close.Enabled = false;
            progress.Value = 0;
            status.Text = "Проверка GitHub…";
            var updates = new Progress<int>(value => { progress.Value = value; status.Text = "Скачивание… " + value + "%"; });
            try
            {
                var version = await Task.Run(() => Install(updates));
                progress.Value = 100;
                status.Text = "Установлена Kitty Memory Leap " + version;
                install.Text = "Запустить игру";
                installed = true;
            }
            catch (Exception error)
            {
                status.Text = "Установка прервана";
                MessageBox.Show(form, error.Message, "Kitty Memory Leap Download Wizard", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
            finally
            {
                busy = false;
                close.Enabled = install.Enabled = true;
            }
        };
        Application.Run(form);
    }

    static HttpWebResponse Get(string url)
    {
        var request = (HttpWebRequest)WebRequest.Create(url);
        request.UserAgent = "Kitty-Memory-Leap-Setup";
        request.CachePolicy = new System.Net.Cache.RequestCachePolicy(System.Net.Cache.RequestCacheLevel.NoCacheNoStore);
        request.Timeout = 15000;
        request.ReadWriteTimeout = 20000;
        return (HttpWebResponse)request.GetResponse();
    }

    static Version FileVersion(string path)
    {
        if (!File.Exists(path)) return new Version(0, 0, 0);
        var info = FileVersionInfo.GetVersionInfo(path);
        return new Version(info.FileMajorPart, info.FileMinorPart, info.FileBuildPart);
    }

    static string Hash(string path)
    {
        using (var file = File.OpenRead(path))
        using (var sha = SHA256.Create())
            return BitConverter.ToString(sha.ComputeHash(file)).Replace("-", "").ToLowerInvariant();
    }

    static void MoveIntoPlace(string source, string destination)
    {
        if (File.Exists(destination)) File.Replace(source, destination, null);
        else File.Move(source, destination);
    }

    static Version Install(IProgress<int> progress)
    {
        Dictionary<string, object> release;
        using (var response = Get("https://api.github.com/repos/" + Repo + "/releases/latest"))
        using (var reader = new StreamReader(response.GetResponseStream()))
            release = Json.Deserialize<Dictionary<string, object>>(reader.ReadToEnd());
        var tag = (string)release["tag_name"];
        Version version;
        if (!Version.TryParse(tag.TrimStart('v'), out version) || version.Build < 0 || version.Revision >= 0)
            throw new InvalidDataException("Версия релиза на GitHub имеет неверный формат.");
        if (version < new Version(1, 4, 26))
            throw new InvalidDataException("GitHub пока не отдаёт актуальный релиз. Повтори установку позже.");
        Directory.CreateDirectory(Folder);
        string destination = Path.Combine(Folder, Exe);
        var url = "https://github.com/" + Repo + "/releases/download/" + tag + "/" + Exe;
        foreach (Dictionary<string, object> asset in (System.Collections.IEnumerable)release["assets"])
        {
            if (!Equals(asset["name"], Exe) || !Equals(asset["browser_download_url"], url)) continue;
            var digest = asset["digest"] as string ?? "";
            long size = Convert.ToInt64(asset["size"]);
            if (!System.Text.RegularExpressions.Regex.IsMatch(digest, "^sha256:[a-f0-9]{64}$") || size < 1 || size > 512L * 1024 * 1024)
                throw new InvalidDataException("В релизе отсутствует корректная контрольная сумма игры.");
            digest = digest.Substring(7);
            if (File.Exists(destination) && new FileInfo(destination).Length == size &&
                FileVersion(destination) == version && Hash(destination) == digest)
                return version;
            string temp = Path.Combine(Folder, Guid.NewGuid() + ".part");
            try
            {
                {
                    using (var response = Get(url))
                    using (var stream = response.GetResponseStream())
                    using (var output = File.Create(temp))
                    {
                        byte[] buffer = new byte[128 * 1024];
                        long received = 0;
                        int count;
                        while ((count = stream.Read(buffer, 0, buffer.Length)) != 0)
                        {
                            received += count;
                            if (received > size) throw new InvalidDataException("Получен файл неверного размера.");
                            output.Write(buffer, 0, count);
                            if (progress != null) progress.Report((int)(received * 100 / size));
                        }
                        if (received != size) throw new InvalidDataException("Загрузка прервалась.");
                    }
                    if (Hash(temp) != digest || FileVersion(temp) != version)
                        throw new InvalidDataException("Версия или контрольная сумма файла не совпала с релизом.");
                    try { MoveIntoPlace(temp, destination); }
                    catch (IOException error) { throw new IOException("Закрой открытую игру и повтори установку.", error); }
                }
                return version;
            }
            finally { File.Delete(temp); }
        }
        throw new InvalidDataException("В последнем релизе отсутствует " + Exe + ".");
    }

    static void Start(string target, string args)
    {
        Process.Start(new ProcessStartInfo(target, args) { WorkingDirectory = Folder, UseShellExecute = false });
    }

}
