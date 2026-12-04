#ifndef UniversalInstaller
#ifndef GameVersion
  #error GameVersion is required
#endif
#ifndef StandaloneDir
#ifndef GameSHA256
  #error GameSHA256 is required
#endif
#ifndef GameSize
  #error GameSize is required
#endif
#endif

#endif

#ifdef SliceBuild
#define GameName "A Letter Dated Tomorrow"
#define StartMenuFolder "KotyarkichDev\A Letter Dated Tomorrow"
#define PreviousSliceName "Kitty Memory Leap 2.5D"
#else
#define GameName "Kitty Memory Leap"
#define StartMenuFolder "KotyarkichDev\Kitty Memory Leap"
#endif
#define GameExe "KittyMemoryLeap.exe"
#ifdef NetworkArchive
#define DownloadAsset "KittyMemoryLeapGame.zip"
#else
#define DownloadAsset GameExe
#endif
#ifdef DlcSHA256
#ifndef DlcSize
  #error DlcSize is required when DlcSHA256 is provided
#endif
#define DlcFile "between-beats.json"
#define DlcRelease "/releases/download/v1.5.7/" + DlcFile
#endif
#define Repository "https://github.com/Kotyarkich/Kitty-Memory-Leap"
#ifndef UniversalInstaller
#define ReleaseURL Repository + "/releases/download/v" + GameVersion + "/" + GameExe
#endif

[Setup]
#ifdef SliceBuild
AppId={{1CB059CB-613F-4F7C-9EB2-A32AE7612409}
#else
AppId={{F9E74957-FA6B-476A-A266-4BD7B364FD9C}
#endif
AppName={#GameName}
AppVerName={#GameName}
#ifdef UniversalInstaller
AppVersion={code:InstalledReleaseVersion}
#else
AppVersion={#GameVersion}
#endif
AppPublisher=KotyarkichDev
AppPublisherURL=https://kotyarkichdev.itch.io/kitty-memory-leap
AppCopyright=© 2026 KotyarkichDev
UninstallDisplayName={#GameName} - KotyarkichDev
AppSupportURL={#Repository}/issues
#ifdef SliceBuild
LicenseFile=..\docs\LICENSE.txt
AppUpdatesURL={#Repository}/releases
#else
LicenseFile=..\pygame-legacy\LICENSE.txt
AppUpdatesURL={#Repository}/releases/latest
#endif
DefaultDirName={autopf}\{#GameName}
DefaultGroupName={#StartMenuFolder}
DisableDirPage=no
AllowNoIcons=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=commandline
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
WizardStyle=modern dark
DisableStartupPrompt=yes
ShowLanguageDialog=no
WizardBackImageFile=WizardBackground.png
WizardBackColor=#0C1324
WizardBackImageOpacity=82
WizardImageFile=
WizardSmallImageFile=..\pygame-legacy\assets\logo_kotyarkichdev.png
WizardSizePercent=125,118
SetupIconFile=KittyInstaller.ico
UninstallFilesDir={app}
UninstallDisplayIcon={app}\game\{#GameExe}
Compression=lzma2
SolidCompression=yes
#ifdef UniversalInstaller
OutputDir=..\installer-release
VersionInfoVersion=1.0.0.0
#else
#ifdef SliceBuild
OutputDir=..\build\release-2.5d
#else
OutputDir=..\release-{#GameVersion}
#endif
VersionInfoVersion={#GameVersion}.0
#endif
#ifdef NetworkArchive
OutputBaseFilename=KittyMemoryLeapNetworkSetup
ArchiveExtraction=full
DisableWelcomePage=no
#else
#ifdef SliceBuild
OutputBaseFilename=KittyMemoryLeap2.5DInstaller
#else
OutputBaseFilename=KittyMemoryLeapInstaller
#endif
#endif
VersionInfoCompany=KotyarkichDev
VersionInfoCopyright=© 2026 KotyarkichDev
VersionInfoDescription={#GameName} Installation Wizard
VersionInfoProductName={#GameName}
CloseApplications=yes
CloseApplicationsFilter=*.exe
RestartApplications=no
UsePreviousAppDir=yes
UsePreviousGroup=yes
UsePreviousSetupType=yes
UsePreviousTasks=yes
UsePreviousLanguage=yes

[Languages]
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Types]
Name: "game"; Description: "{cm:GameOnly}"
#ifdef DlcSHA256
Name: "full"; Description: "{cm:GameWithDlc}"
#endif
Name: "custom"; Description: "{cm:CustomInstallation}"; Flags: iscustom

[Components]
#ifdef DlcSHA256
Name: "game"; Description: "{#GameName}"; Types: game full custom; Flags: fixed
#else
#ifdef NetworkArchive
Name: "game"; Description: "{#GameName}"; Types: game custom; Flags: fixed; ExtraDiskSpaceRequired: 102467762
#else
Name: "game"; Description: "{#GameName}"; Types: game custom; Flags: fixed
#endif
#endif
#ifdef DlcSHA256
Name: "betweenbeats"; Description: "{cm:StoryDlc}"; Types: full
#endif

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Dirs]
Name: "{app}\dlcs"; Flags: uninsneveruninstall
Name: "{app}\mods"; Flags: uninsneveruninstall

[Files]
#ifdef SliceBuild
Source: "..\docs\LICENSE.txt"; DestDir: "{app}"; Components: game; Flags: ignoreversion
Source: "{#StandaloneDir}\README.txt"; DestDir: "{app}"; Components: game; Flags: ignoreversion
Source: "{#StandaloneDir}\CREDITS.txt"; DestDir: "{app}"; Components: game; Flags: ignoreversion
#else
Source: "{tmp}\kitty-dlc-staging\*.json"; DestDir: "{app}\dlcs"; Flags: external skipifsourcedoesntexist ignoreversion
Source: "..\pygame-legacy\LICENSE.txt"; DestDir: "{app}"; Components: game; Flags: ignoreversion
Source: "..\pygame-legacy\README.txt"; DestDir: "{app}"; Components: game; Flags: ignoreversion
Source: "..\pygame-legacy\CREDITS.txt"; DestDir: "{app}"; Components: game; Flags: ignoreversion
#endif
#ifdef NetworkArchive
Source: "{tmp}\{#DownloadAsset}"; DestDir: "{app}\game"; Components: game; Flags: external extractarchive ignoreversion recursesubdirs createallsubdirs
#else
#ifdef StandaloneDir
Source: "{#StandaloneDir}\*"; DestDir: "{app}\game"; Components: game; Flags: ignoreversion recursesubdirs createallsubdirs
#else
#ifdef UniversalInstaller
Source: "{tmp}\{#GameExe}"; DestDir: "{app}\game"; Components: game; Flags: external ignoreversion
#else
Source: "{#ReleaseURL}"; DestDir: "{app}\game"; DestName: "{#GameExe}"; ExternalSize: {#GameSize}; Hash: "{#GameSHA256}"; Components: game; Flags: external download ignoreversion
#endif
#endif
#endif
#ifdef DlcSHA256
Source: "{#Repository}{#DlcRelease}"; DestDir: "{app}\dlcs"; DestName: "{#DlcFile}"; ExternalSize: {#DlcSize}; Hash: "{#DlcSHA256}"; Components: betweenbeats; Flags: external download ignoreversion
#endif

[InstallDelete]
Type: files; Name: "{autostartup}\{#GameName}.lnk"
#ifdef SliceBuild
Type: files; Name: "{autodesktop}\{#PreviousSliceName}.lnk"; Check: UpgradingSliceInstallation
Type: files; Name: "{autoprograms}\KotyarkichDev\{#PreviousSliceName}\{#PreviousSliceName} (KotyarkichDev).lnk"; Check: UpgradingSliceInstallation
Type: dirifempty; Name: "{autoprograms}\KotyarkichDev\{#PreviousSliceName}"; Check: UpgradingSliceInstallation
#endif

[Icons]
Name: "{autoprograms}\{#StartMenuFolder}\{#GameName} (KotyarkichDev)"; Filename: "{app}\game\{#GameExe}"; WorkingDir: "{app}\game"; Check: CreateStartMenuShortcut
Name: "{autodesktop}\{#GameName}"; Filename: "{app}\game\{#GameExe}"; WorkingDir: "{app}\game"; Tasks: desktopicon

[Run]
Filename: "{app}\game\{#GameExe}"; Description: "{cm:LaunchProgram,{#GameName}}"; Flags: nowait postinstall skipifsilent unchecked runasoriginaluser
Filename: "{app}\game\{#GameExe}"; Parameters: "--cleanup-update ""{srcexe}"""; WorkingDir: "{app}\game"; Flags: nowait skipifnotsilent runasoriginaluser; Check: IsGameUpdate

[Messages]
ru.WelcomeLabel1=Установка {#GameName}
en.WelcomeLabel1=Install {#GameName}
#ifdef SliceBuild
ru.WelcomeLabel2=Приключение от KotyarkichDev.%n%nВыберите папку установки и ярлыки.
en.WelcomeLabel2=An adventure by KotyarkichDev.%n%nChoose the installation folder and shortcuts.
#else
ru.WelcomeLabel2=Платформер от KotyarkichDev.%n%nВыберите папку установки, ярлыки и доступные дополнения.
en.WelcomeLabel2=A platformer by KotyarkichDev.%n%nChoose the installation folder, shortcuts, and available add-ons.
#endif
ru.WizardSelectComponents=Выборочная установка
en.WizardSelectComponents=Custom installation
ru.SelectComponentsDesc=Основная игра и дополнения
en.SelectComponentsDesc=Base game and add-ons
ru.SelectComponentsLabel2=Отметьте дополнения, которые хотите установить.
en.SelectComponentsLabel2=Select any add-ons you want to install.
ru.SelectStartMenuFolderDesc=Ярлык в меню «Пуск»
en.SelectStartMenuFolderDesc=Start Menu shortcut
ru.SelectStartMenuFolderLabel3=Ярлык будет в папке KotyarkichDev → {#GameName}.
en.SelectStartMenuFolderLabel3=The shortcut will appear under KotyarkichDev → {#GameName}.
ru.SelectStartMenuFolderBrowseLabel=Если ярлык не нужен, отметьте флажок внизу.
en.SelectStartMenuFolderBrowseLabel=Use the checkbox below to skip creating the shortcut.

[CustomMessages]
ru.InstalledBadge=Установлено
en.InstalledBadge=Installed
ru.ReinstallPrompt=Игра {#GameName} уже установлена в выбранной папке. Хотите переустановить её?
en.ReinstallPrompt={#GameName} is already installed in the selected folder. Do you want to reinstall it?
ru.NoDlc=Доступных DLC пока нет.
en.NoDlc=No DLC is available yet.
ru.DlcChoices=Выберите дополнения
en.DlcChoices=Select add-ons
ru.DlcPaid=требуется ключ
en.DlcPaid=key required
ru.DlcKeysTitle=Ключ дополнения
en.DlcKeysTitle=Add-on key
ru.DlcKeysHelp=Введите ключ. Он будет проверен по указанному адресу.
en.DlcKeysHelp=Enter your key. It will be verified at the address below.
ru.InvalidDlcKey=Ключ не принят. Проверьте ключ и попробуйте ещё раз.
en.InvalidDlcKey=The key was not accepted. Check it and try again.
ru.NewerDlcGame=Для выбранного DLC требуется более новая версия игры.
en.NewerDlcGame=The selected DLC requires a newer version of the game.
ru.InvalidDlcCatalog=Не удалось проверить каталог DLC.
en.InvalidDlcCatalog=Could not verify the DLC catalog.
ru.GameOnly=Только игра
en.GameOnly=Game only
ru.GameWithDlc=Игра и сюжетное DLC
en.GameWithDlc=Game and story DLC
ru.StoryDlc=Между ударами
en.StoryDlc=Between Beats
ru.CustomInstallation=Выборочная установка
en.CustomInstallation=Custom installation
ru.NewerVersion=В выбранной папке уже установлена более новая версия игры.
en.NewerVersion=A newer version of the game is already installed in this folder.

ru.DownloadTitle=Загрузка {#GameName}
en.DownloadTitle=Downloading {#GameName}
ru.DownloadDescription=Мастер получает последний релиз с GitHub.
en.DownloadDescription=Setup is fetching the latest GitHub release.
ru.InvalidRelease=Не удалось проверить версию и SHA-256 релиза GitHub.
en.InvalidRelease=Unable to verify the GitHub release version and SHA-256.

[Code]
#ifndef SliceBuild
#include "OfficialDLC.iss"
#endif

var
  InstalledBadge: TNewStaticText;

procedure InitializeWizard;
begin
#ifndef SliceBuild
  InitializeDlc;
#endif
  InstalledBadge := TNewStaticText.Create(WizardForm);
  InstalledBadge.Parent := WizardForm.ComponentsList.Parent;
  InstalledBadge.Caption := CustomMessage('InstalledBadge');
  InstalledBadge.Font.Color := $0089DF80;
  InstalledBadge.Font.Style := [fsBold];
  InstalledBadge.AutoSize := True;
  InstalledBadge.Left := WizardForm.ComponentsList.Left + WizardForm.ComponentsList.Width - InstalledBadge.Width;
  InstalledBadge.Top := WizardForm.ComponentsList.Top + WizardForm.ComponentsList.Height + ScaleY(5);
  InstalledBadge.Visible := False;
  WizardForm.GroupEdit.Text := '{#StartMenuFolder}';
  WizardForm.GroupEdit.ReadOnly := True;
  WizardForm.GroupEdit.Visible := False;
  WizardForm.GroupBrowseButton.Visible := False;
end;

function GetInstalledGameVersion(var Version: Int64): Boolean;
begin
  Result := GetPackedVersion(ExpandConstant('{app}\game\{#GameExe}'), Version);
  if not Result then
    Result := GetPackedVersion(ExpandConstant('{app}\{#GameExe}'), Version);
end;

#ifdef SliceBuild
function UpgradingSliceInstallation: Boolean;
begin
  Result := FileExists(ExpandConstant('{app}\game\KittyDiscordPresence.exe'));
end;
#endif

procedure CurPageChanged(PageID: Integer);
var
  Version: Int64;
begin
  if PageID = wpSelectComponents then begin
    InstalledBadge.Visible := GetInstalledGameVersion(Version);
#ifndef SliceBuild
    LoadDlcCatalog;
#endif
  end;
end;

function NextButtonClick(PageID: Integer): Boolean;
var
  Version: Int64;
begin
  Result := True;
  if (PageID = wpReady) and not WizardSilent and GetInstalledGameVersion(Version) then
    Result := MsgBox(CustomMessage('ReinstallPrompt'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES;
end;

procedure RegisterExtraCloseApplicationsResources;
begin
  RegisterExtraCloseApplicationsResource(False, ExpandConstant('{app}\{#GameExe}'));
  RegisterExtraCloseApplicationsResource(False, ExpandConstant('{app}\game\{#GameExe}'));
end;

#ifndef SliceBuild
procedure CurStepChanged(CurStep: TSetupStep);
var
  LegacyPath: String;
  Version: Int64;
begin
  if CurStep = ssPostInstall then begin
    LegacyPath := ExpandConstant('{app}\{#GameExe}');
    if GetPackedVersion(ExpandConstant('{app}\game\{#GameExe}'), Version) and
       FileExists(LegacyPath) then
      if not DeleteFile(LegacyPath) then
        RestartReplace(LegacyPath, '');
  end;
end;
#endif

function CreateStartMenuShortcut: Boolean;
begin
  Result := not WizardNoIcons;
end;

function IsGameUpdate: Boolean;
var
  Index: Integer;
begin
  Result := False;
  for Index := 1 to ParamCount do
    if CompareText(ParamStr(Index), '/GAMEUPDATE') = 0 then
      Result := True;
end;

#ifdef UniversalInstaller
#include "LatestRelease.iss"
#else
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  CurrentVersion, ReleaseVersion: Int64;
#ifndef SliceBuild
  Page: TDownloadWizardPage;
#endif
begin
  Result := '';
#ifdef SliceBuild
  if (FileExists(ExpandConstant('{app}\{#GameExe}')) or
      FileExists(ExpandConstant('{app}\game\{#GameExe}'))) and
     not UpgradingSliceInstallation then begin
    if ActiveLanguage = 'ru' then
      Result := 'Выберите отдельную папку для {#GameName}.'
    else
      Result := 'Choose a separate directory for {#GameName}.';
    Exit;
  end;
#endif
  if GetInstalledGameVersion(CurrentVersion) and
     StrToVersion('{#GameVersion}.0', ReleaseVersion) and
     (ComparePackedVersion(CurrentVersion, ReleaseVersion) > 0) then
    Result := CustomMessage('NewerVersion');
#ifndef SliceBuild
  if (Result <> '') or not SelectedDlc then Exit;
  if not ForceDirectories(ExpandConstant('{tmp}\kitty-dlc-staging')) then begin
    Result := CustomMessage('InvalidDlcCatalog');
    Exit;
  end;
  Page := CreateDownloadPage(CustomMessage('DownloadTitle'), CustomMessage('DownloadDescription'), nil);
  Page.Show;
  try
    try
      FetchOfficialDLC('{#GameVersion}');
    except
      Result := GetExceptionMessage;
    end;
  finally
    Page.Hide;
  end;
#endif
end;


#endif



