using Microsoft.Win32;
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace DstsRuInstaller
{
    internal static class Program
    {
        [STAThread]
        private static int Main(string[] args)
        {
            InstallerCore core = new InstallerCore(AppDomain.CurrentDomain.BaseDirectory);

            try
            {
                if (args.Length >= 2 && IsSwitch(args[0], "install"))
                {
                    core.Install(args[1], null);
                    return 0;
                }
                if (args.Length >= 2 && IsSwitch(args[0], "restore"))
                {
                    core.RestoreLatest(args[1], null);
                    return 0;
                }
            }
            catch
            {
                return 1;
            }

            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new MainForm(core));
            return 0;
        }

        private static bool IsSwitch(string value, string name)
        {
            return string.Equals(value, "/" + name, StringComparison.OrdinalIgnoreCase)
                || string.Equals(value, "--" + name, StringComparison.OrdinalIgnoreCase);
        }
    }

    internal sealed class MainForm : Form
    {
        private readonly InstallerCore core;
        private readonly TextBox pathTextBox;
        private readonly TextBox logTextBox;
        private readonly Button browseButton;
        private readonly Button detectButton;
        private readonly Button installButton;
        private readonly Button restoreButton;
        private readonly Button backupsButton;
        private readonly Button updateButton;

        public MainForm(InstallerCore core)
        {
            this.core = core;

            Text = "Digimon Story Time Stranger RU - установщик v" + InstallerMetadata.Version;
            StartPosition = FormStartPosition.CenterScreen;
            MinimumSize = new Size(760, 660);
            Size = new Size(860, 700);
            Font = new Font("Segoe UI", 9F);
            BackColor = Color.FromArgb(246, 248, 252);
            Icon associatedIcon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
            if (associatedIcon != null)
            {
                Icon = associatedIcon;
            }

            PictureBox banner = new PictureBox();
            banner.Anchor = AnchorStyles.Left | AnchorStyles.Top | AnchorStyles.Right;
            banner.Location = new Point(0, 0);
            banner.Size = new Size(ClientSize.Width, 170);
            banner.SizeMode = PictureBoxSizeMode.StretchImage;
            banner.Image = LoadImageResource("DstsRuInstaller.banner.png");
            Controls.Add(banner);

            Label title = new Label();
            title.Text = "Digimon Story Time Stranger RU";
            title.Font = new Font(Font.FontFamily, 16F, FontStyle.Bold);
            title.ForeColor = Color.White;
            title.BackColor = Color.Transparent;
            title.AutoSize = true;
            title.Location = new Point(22, 24);
            banner.Controls.Add(title);

            Label subtitle = new Label();
            subtitle.Text = "Русский перевод";
            subtitle.Font = new Font(Font.FontFamily, 10F, FontStyle.Regular);
            subtitle.ForeColor = Color.FromArgb(225, 238, 255);
            subtitle.BackColor = Color.Transparent;
            subtitle.AutoSize = true;
            subtitle.Location = new Point(24, 58);
            banner.Controls.Add(subtitle);

            Label pathLabel = new Label();
            pathLabel.Text = "Папка игры";
            pathLabel.AutoSize = true;
            pathLabel.Location = new Point(20, 195);
            Controls.Add(pathLabel);

            pathTextBox = new TextBox();
            pathTextBox.Anchor = AnchorStyles.Left | AnchorStyles.Top | AnchorStyles.Right;
            pathTextBox.Location = new Point(23, 219);
            pathTextBox.Size = new Size(500, 24);
            Controls.Add(pathTextBox);

            browseButton = new Button();
            browseButton.Anchor = AnchorStyles.Top | AnchorStyles.Right;
            browseButton.Text = "Обзор...";
            browseButton.Location = new Point(536, 217);
            browseButton.Size = new Size(86, 28);
            browseButton.Click += delegate { BrowseForGameDir(); };
            Controls.Add(browseButton);

            detectButton = new Button();
            detectButton.Anchor = AnchorStyles.Top | AnchorStyles.Right;
            detectButton.Text = "Найти автоматически";
            detectButton.Location = new Point(630, 217);
            detectButton.Size = new Size(156, 28);
            detectButton.Click += delegate { DetectGameDir(true); };
            Controls.Add(detectButton);

            installButton = new Button();
            installButton.Text = "Установить перевод";
            installButton.Location = new Point(23, 263);
            installButton.Size = new Size(170, 34);
            installButton.Click += delegate { RunOperation(false); };
            Controls.Add(installButton);

            restoreButton = new Button();
            restoreButton.Text = "Восстановить бэкап";
            restoreButton.Location = new Point(205, 263);
            restoreButton.Size = new Size(170, 34);
            restoreButton.Click += delegate { RunOperation(true); };
            Controls.Add(restoreButton);

            backupsButton = new Button();
            backupsButton.Text = "Открыть бэкапы";
            backupsButton.Location = new Point(387, 263);
            backupsButton.Size = new Size(150, 34);
            backupsButton.Click += delegate { OpenBackups(); };
            Controls.Add(backupsButton);

            updateButton = new Button();
            updateButton.Text = "Релизы на GitHub";
            updateButton.Location = new Point(549, 263);
            updateButton.Size = new Size(190, 34);
            updateButton.Click += delegate { OpenReleases(); };
            Controls.Add(updateButton);

            logTextBox = new TextBox();
            logTextBox.Anchor = AnchorStyles.Left | AnchorStyles.Top | AnchorStyles.Right | AnchorStyles.Bottom;
            logTextBox.Location = new Point(23, 317);
            logTextBox.Multiline = true;
            logTextBox.ReadOnly = true;
            logTextBox.ScrollBars = ScrollBars.Vertical;
            logTextBox.Size = new Size(763, 300);
            logTextBox.BackColor = Color.White;
            Controls.Add(logTextBox);

            Load += delegate
            {
                Log("Версия установщика: " + InstallerMetadata.Version);
                Log("Файлы перевода " + core.PayloadDescription + ".");
                Log("Устанавливаются только архивы игры. Модуль ввода кириллицы в комплект не входит.");
                DetectGameDir(false);
            };
        }

        private static Image LoadImageResource(string name)
        {
            Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
            if (stream == null)
            {
                return null;
            }
            return Image.FromStream(stream);
        }

        private void BrowseForGameDir()
        {
            using (FolderBrowserDialog dialog = new FolderBrowserDialog())
            {
                dialog.Description = "Выберите корневую папку игры";
                dialog.ShowNewFolderButton = false;
                if (Directory.Exists(pathTextBox.Text))
                {
                    dialog.SelectedPath = pathTextBox.Text;
                }

                if (dialog.ShowDialog(this) == DialogResult.OK)
                {
                    pathTextBox.Text = dialog.SelectedPath;
                    ValidateSelectedDir();
                }
            }
        }

        private void DetectGameDir(bool showMessage)
        {
            string detected = core.FindGameDir();
            if (!string.IsNullOrEmpty(detected))
            {
                pathTextBox.Text = detected;
                Log("Найдена папка игры: " + detected);
                ValidateSelectedDir();
            }
            else if (showMessage)
            {
                MessageBox.Show(this, "Автоматически найти папку игры не удалось. Выберите её вручную.", "Папка не найдена", MessageBoxButtons.OK, MessageBoxIcon.Information);
            }
            else
            {
                Log("Автопоиск не нашёл игру. Укажите папку вручную.");
            }
        }

        private bool ValidateSelectedDir()
        {
            string dir = pathTextBox.Text.Trim();
            if (!Directory.Exists(dir))
            {
                Log("Папка не найдена: " + dir);
                return false;
            }

            try
            {
                core.ValidateGameDir(dir);
                Log("Папка подходит: " + dir);
                string version = core.GetInstalledVersion(dir);
                if (!string.IsNullOrEmpty(version)) Log("Установлен перевод v" + version);
                return true;
            }
            catch (Exception ex)
            {
                Log("Проверка не прошла: " + ex.Message);
                return false;
            }
        }

        private void RunOperation(bool restore)
        {
            string dir = pathTextBox.Text.Trim();
            if (string.IsNullOrEmpty(dir) || !Directory.Exists(dir))
            {
                MessageBox.Show(this, "Выберите существующую папку игры.", "Нужна папка игры", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }

            SetBusy(true);
            Log(restore ? "Восстановление последнего бэкапа..." : "Установка перевода...");

            Task.Factory.StartNew(delegate
            {
                if (restore)
                {
                    core.RestoreLatest(dir, LogFromWorker);
                }
                else
                {
                    core.Install(dir, LogFromWorker);
                }
            }).ContinueWith(delegate(Task task)
            {
                BeginInvoke((Action)delegate
                {
                    SetBusy(false);
                    if (task.Exception != null)
                    {
                        Exception ex = task.Exception.GetBaseException();
                        Log("Ошибка: " + ex.Message);
                        MessageBox.Show(this, ex.Message, "Ошибка", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    }
                    else
                    {
                        string message = restore
                            ? "Бэкап восстановлен."
                            : "Перевод установлен. Оригинальные файлы сохранены в бэкап."
                                + Environment.NewLine + Environment.NewLine
                                + InstallerMetadata.DialogueHistoryNotice;
                        Log(message);
                        MessageBox.Show(this, message, "Готово", MessageBoxButtons.OK, MessageBoxIcon.Information);
                    }
                });
            });
        }

        private void OpenBackups()
        {
            string dir = pathTextBox.Text.Trim();
            if (string.IsNullOrEmpty(dir))
            {
                return;
            }

            string backups = Path.Combine(dir, "_dsts_ru_backups");
            if (!Directory.Exists(backups))
            {
                MessageBox.Show(this, "Папка бэкапов пока не создана.", "Бэкапы", MessageBoxButtons.OK, MessageBoxIcon.Information);
                return;
            }

            if ((File.GetAttributes(backups) & FileAttributes.ReparsePoint) == 0)
                Process.Start(Path.GetFullPath(backups));
        }

        private void OpenReleases()
        {
            try
            {
                Process.Start(InstallerMetadata.ReleasesUrl);
            }
            catch (Exception ex)
            {
                Log("Не удалось открыть браузер. " + ex.Message);
                Log(InstallerMetadata.ReleasesUrl);
            }
        }

        private void SetBusy(bool busy)
        {
            browseButton.Enabled = !busy;
            detectButton.Enabled = !busy;
            installButton.Enabled = !busy;
            restoreButton.Enabled = !busy;
            backupsButton.Enabled = !busy;
            updateButton.Enabled = !busy;
            pathTextBox.Enabled = !busy;
            Cursor = busy ? Cursors.WaitCursor : Cursors.Default;
        }

        private void LogFromWorker(string message)
        {
            BeginInvoke((Action)delegate { Log(message); });
        }

        private void Log(string message)
        {
            logTextBox.AppendText("[" + DateTime.Now.ToString("HH:mm:ss") + "] " + message + Environment.NewLine);
        }
    }

    internal static class InstallerMetadata
    {
        public const string ReleasesUrl = "https://github.com/AceAsket/Digimon-Story-Time-Stranger-RU/releases";
        public const string DialogueHistoryNotice = "Важно: «История диалогов» хранит в сохранении текст уже показанных реплик. Установка или обновление перевода не меняет старые записи; новые и повторно показанные реплики отображаются в актуальной редакции.";

        public static string Version
        {
            get
            {
                using (Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("DstsRuInstaller.version.txt"))
                {
                    if (stream == null)
                    {
                        return "dev";
                    }

                    using (StreamReader reader = new StreamReader(stream, Encoding.UTF8))
                    {
                        string value = reader.ReadToEnd().Trim();
                        return string.IsNullOrEmpty(value) ? "dev" : value;
                    }
                }
            }
        }
    }

    internal sealed class InstallerCore
    {
        private static readonly string[] RequiredGameDataPayloadFiles = new[]
        {
            "app_text01.dx11.mvgl",
            "patch_text01.dx11.mvgl"
        };

        private static readonly string[] GameExecutableNames = new[]
        {
            "Digimon Story Time Stranger.exe",
            "Digimon Story Time Stranger Demo.exe"
        };

        private static readonly string[] OptionalPayloadFiles = new[]
        {
            "addcont_01_text01.dx11.mvgl",
            "addcont_02_text01.dx11.mvgl",
            "addcont_03_text01.dx11.mvgl",
            "addcont_05_text01.dx11.mvgl",
            "addcont_07_text01.dx11.mvgl",
            "addcont_12_text01.dx11.mvgl",
            "addcont_17_text01.dx11.mvgl"
        };

        private static readonly string[] GameDataPayloadFiles =
            RequiredGameDataPayloadFiles.Concat(OptionalPayloadFiles).ToArray();
        private const string PayloadResourcePrefix = "DstsRuPayload.";
        private const string InstalledVersionFileName = "_dsts_ru_translation_version.txt";

        public readonly string BaseDir;
        public readonly string PayloadDir;
        private readonly HashSet<string> embeddedPayloadFiles;

        public InstallerCore(string baseDir)
        {
            BaseDir = Path.GetFullPath(baseDir);
            PayloadDir = Path.Combine(BaseDir, "payload");
            embeddedPayloadFiles = new HashSet<string>(
                Assembly.GetExecutingAssembly()
                    .GetManifestResourceNames()
                    .Where(name => name.StartsWith(PayloadResourcePrefix, StringComparison.Ordinal))
                    .Select(name => name.Substring(PayloadResourcePrefix.Length)),
                StringComparer.OrdinalIgnoreCase);
        }

        public bool HasEmbeddedPayload
        {
            get { return embeddedPayloadFiles.Count > 0; }
        }

        public string PayloadDescription
        {
            get
            {
                if (HasEmbeddedPayload)
                {
                    return "встроены в установщик";
                }
                return "находятся в " + PayloadDir;
            }
        }

        public string FindGameDir()
        {
            foreach (string common in FindSteamCommonDirs())
            {
                string[] candidates = new[]
                {
                    Path.Combine(common, "Digimon Story Time Stranger"),
                    Path.Combine(common, "Digimon Story Time Stranger Demo")
                };

                foreach (string candidate in candidates)
                {
                    if (Directory.Exists(candidate))
                    {
                        return Path.GetFullPath(candidate);
                    }
                }
            }

            return null;
        }

        public void ValidateGameDir(string root)
        {
            string fullRoot = Path.GetFullPath(root);
            if (!GameExecutableNames.Any(file => File.Exists(Path.Combine(fullRoot, file))))
            {
                throw new InvalidOperationException(
                    "В выбранной папке нет исполняемого файла Digimon Story Time Stranger. "
                    + "Выберите корневую папку игры, а не gamedata и не родительский каталог.");
            }
            foreach (string file in RequiredGameDataPayloadFiles)
            {
                FindTargetFile(fullRoot, file);
            }
        }

        public string GetInstalledVersion(string root)
        {
            try
            {
                string versionFile = Path.Combine(Path.GetFullPath(root), InstalledVersionFileName);
                if (!File.Exists(versionFile))
                {
                    return null;
                }

                string version = File.ReadAllText(versionFile, Encoding.UTF8).Trim();
                return string.IsNullOrEmpty(version) ? null : version;
            }
            catch
            {
                return null;
            }
        }

        public void Install(string root, Action<string> log)
        {
            string fullRoot = Path.GetFullPath(root);
            ValidateGameDir(fullRoot);
            Dictionary<string, byte[]> packages = ReadVerifiedPackages();
            string backupRoot = Path.Combine(fullRoot, "_dsts_ru_backups");
            RejectLink(backupRoot);
            string backupDir = Path.Combine(backupRoot, DateTime.Now.ToString("yyyyMMdd-HHmmss-fffffff"));
            if (Directory.Exists(backupDir))
                throw new IOException("Такая резервная копия уже существует.");
            Directory.CreateDirectory(backupDir);

            // Finish all backups before replacing any game files.
            List<ManifestEntry> entries = new List<ManifestEntry>();
            foreach (string file in GameDataPayloadFiles)
            {
                string target = FindTargetFile(fullRoot, file, OptionalPayloadFiles.Contains(file));
                if (target == null) continue;
                string relative = Path.Combine("gamedata", file);
                string backupFile = Path.Combine(backupDir, relative);
                Directory.CreateDirectory(Path.GetDirectoryName(backupFile));
                Log(log, "Бэкап: " + relative);
                File.Copy(target, backupFile);
                entries.Add(new ManifestEntry(relative, backupFile));
            }

            string marker = Path.Combine(fullRoot, InstalledVersionFileName);
            RejectLink(marker);
            if (File.Exists(marker))
            {
                string savedMarker = Path.Combine(backupDir, InstalledVersionFileName);
                File.Copy(marker, savedMarker);
                entries.Add(new ManifestEntry(InstalledVersionFileName, savedMarker));
            }
            File.WriteAllText(
                Path.Combine(backupDir, "manifest.json"),
                BuildManifest(fullRoot, entries, File.Exists(marker)
                    ? new List<string>() : new List<string> { InstalledVersionFileName }),
                new UTF8Encoding(false));

            foreach (ManifestEntry entry in entries)
            {
                if (entry.RelativePath == InstalledVersionFileName) continue;
                Log(log, "Установка: " + entry.RelativePath);
                File.WriteAllBytes(Path.Combine(fullRoot, entry.RelativePath), packages[Path.GetFileName(entry.RelativePath)]);
            }
            File.WriteAllText(marker, InstallerMetadata.Version + Environment.NewLine, new UTF8Encoding(false));
            Log(log, "Версия перевода: " + InstallerMetadata.Version);
            Log(log, "Готово. Бэкап сохранён: " + backupDir);
        }

        public void RestoreLatest(string root, Action<string> log)
        {
            string fullRoot = Path.GetFullPath(root);
            ValidateGameDir(fullRoot);
            string backupRoot = Path.Combine(fullRoot, "_dsts_ru_backups");
            RejectLink(backupRoot);
            if (!Directory.Exists(backupRoot))
                throw new InvalidOperationException("Папка бэкапов не найдена: " + backupRoot);

            DirectoryInfo latest = new DirectoryInfo(backupRoot)
                .GetDirectories()
                .Where(d => (d.Attributes & FileAttributes.ReparsePoint) == 0
                    && Regex.IsMatch(d.Name, @"^\d{8}-\d{6}(-\d{7})?$")
                    && File.Exists(Path.Combine(d.FullName, "manifest.json")))
                .OrderByDescending(d => d.Name, StringComparer.Ordinal)
                .FirstOrDefault();

            if (latest == null)
                throw new InvalidOperationException("Бэкапы не найдены в " + backupRoot);

            // Never copy executables or follow paths/deletion lists from old backups.
            var entries = new List<ManifestEntry>();
            foreach (string file in GameDataPayloadFiles)
            {
                bool optional = OptionalPayloadFiles.Contains(file);
                string source = FindTargetFile(latest.FullName, file, optional);
                if (source == null || FindTargetFile(fullRoot, file, optional) == null) continue;
                entries.Add(new ManifestEntry(Path.Combine("gamedata", file), source));
            }

            string marker = Path.Combine(fullRoot, InstalledVersionFileName);
            string savedMarker = Path.Combine(latest.FullName, InstalledVersionFileName);
            RejectLink(marker);
            RejectLink(savedMarker);
            foreach (ManifestEntry entry in entries)
            {
                Log(log, "Восстановление: " + entry.RelativePath);
                File.Copy(entry.BackupPath, Path.Combine(fullRoot, entry.RelativePath), true);
            }
            if (File.Exists(savedMarker)) File.Copy(savedMarker, marker, true);
            else if (File.Exists(marker)) File.Delete(marker);
            Log(log, "Восстановлен бэкап перевода: " + latest.FullName);
        }

        private Dictionary<string, byte[]> ReadVerifiedPackages()
        {
            Assembly assembly = Assembly.GetExecutingAssembly();
            var packages = new Dictionary<string, byte[]>(StringComparer.OrdinalIgnoreCase);
            using (var manifest = new StreamReader(assembly.GetManifestResourceStream("DstsRuInstaller.sha256")))
            using (var sha256 = SHA256.Create())
            {
                foreach (string file in GameDataPayloadFiles)
                {
                    byte[] data;
                    if (HasEmbeddedPayload)
                    {
                        using (Stream input = assembly.GetManifestResourceStream(PayloadResourcePrefix + file))
                        using (var buffer = new MemoryStream())
                        {
                            if (input == null) throw new InvalidDataException("Нет файла перевода " + file);
                            input.CopyTo(buffer);
                            data = buffer.ToArray();
                        }
                    }
                    else
                    {
                        data = File.ReadAllBytes(Path.Combine(PayloadDir, file));
                    }
                    string hash = BitConverter.ToString(sha256.ComputeHash(data)).Replace("-", "");
                    if (!string.Equals(manifest.ReadLine(), hash + "  " + file, StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException("Контрольная сумма файла перевода не совпала. " + file);
                    packages.Add(file, data);
                }
            }
            return packages;
        }

        private static void RejectLink(string path)
        {
            try
            {
                if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
                    throw new IOException("Обнаружена ссылка вместо папки или файла игры. " + path);
            }
            catch (FileNotFoundException) { }
            catch (DirectoryNotFoundException) { }
        }

        private static string FindTargetFile(string root, string fileName, bool optional = false)
        {
            string directory = Path.Combine(root, "gamedata");
            string target = Path.Combine(directory, fileName);
            RejectLink(directory);
            RejectLink(target);
            if (File.Exists(target)) return target;
            if (optional) return null;
            throw new InvalidOperationException("Не найден файл " + target + ". Проверьте папку игры или резервную копию.");
        }

        private static IEnumerable<string> FindSteamCommonDirs()
        {
            HashSet<string> result = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            string[] registryPaths = new[]
            {
                @"Software\Valve\Steam",
                @"Software\WOW6432Node\Valve\Steam"
            };

            foreach (RegistryKey root in new[] { Registry.CurrentUser, Registry.LocalMachine })
            {
                foreach (string registryPath in registryPaths)
                {
                    using (RegistryKey key = root.OpenSubKey(registryPath))
                    {
                        if (key == null)
                        {
                            continue;
                        }

                        string steamPath = Convert.ToString(key.GetValue("SteamPath") ?? key.GetValue("InstallPath"));
                        if (string.IsNullOrEmpty(steamPath) || !Directory.Exists(steamPath))
                        {
                            continue;
                        }

                        AddCommonDir(result, Path.Combine(steamPath, @"steamapps\common"));
                        string libraryFile = Path.Combine(steamPath, @"steamapps\libraryfolders.vdf");
                        if (File.Exists(libraryFile))
                        {
                            string content = File.ReadAllText(libraryFile);
                            foreach (Match match in Regex.Matches(content, "\"path\"\\s+\"([^\"]+)\""))
                            {
                                string library = match.Groups[1].Value.Replace(@"\\", @"\");
                                AddCommonDir(result, Path.Combine(library, @"steamapps\common"));
                            }
                        }
                    }
                }
            }

            return result;
        }

        private static void AddCommonDir(HashSet<string> result, string path)
        {
            if (Directory.Exists(path))
            {
                result.Add(Path.GetFullPath(path));
            }
        }

        private static string BuildManifest(
            string gameDir,
            List<ManifestEntry> entries,
            List<string> createdFiles)
        {
            StringBuilder builder = new StringBuilder();
            builder.AppendLine("{");
            builder.AppendLine("  \"mod\": \"Digimon Story Time Stranger RU\",");
            builder.AppendLine("  \"created_at\": \"" + JsonEscape(DateTime.Now.ToString("o")) + "\",");
            builder.AppendLine("  \"game_dir\": \"" + JsonEscape(gameDir) + "\",");
            builder.AppendLine("  \"files\": [");
            for (int i = 0; i < entries.Count; i++)
            {
                ManifestEntry entry = entries[i];
                builder.AppendLine("    {");
                builder.AppendLine("      \"relative_path\": \"" + JsonEscape(entry.RelativePath) + "\",");
                builder.AppendLine("      \"backup_path\": \"" + JsonEscape(entry.BackupPath) + "\"");
                builder.Append("    }");
                if (i + 1 < entries.Count)
                {
                    builder.Append(",");
                }
                builder.AppendLine();
            }
            builder.AppendLine("  ],");
            builder.AppendLine("  \"created_files\": [");
            for (int i = 0; i < createdFiles.Count; i++)
            {
                builder.Append("    \"" + JsonEscape(createdFiles[i]) + "\"");
                if (i + 1 < createdFiles.Count)
                {
                    builder.Append(",");
                }
                builder.AppendLine();
            }
            builder.AppendLine("  ]");
            builder.AppendLine("}");
            return builder.ToString();
        }

        private static string JsonEscape(string value)
        {
            return value.Replace("\\", "\\\\").Replace("\"", "\\\"");
        }

        private static void Log(Action<string> log, string message)
        {
            if (log != null)
            {
                log(message);
            }
        }
    }

    internal sealed class ManifestEntry
    {
        public readonly string RelativePath;
        public readonly string BackupPath;

        public ManifestEntry(string relativePath, string backupPath)
        {
            RelativePath = relativePath;
            BackupPath = backupPath;
        }
    }
}
