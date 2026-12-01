; Inno Setup installer for the MoonWalk onedir build.
#define AppName "MoonWalk"
#define AppVersion "1.0.3"
#define AppExeName "MoonWalk.exe"
#define UpgradeId "B7988D76-F898-4978-9680-01E0B4776D7D"

[Setup]
AppId={{{#UpgradeId}}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
UninstallDisplayIcon={app}\{#AppExeName}
SetupIconFile=for-task.ico
OutputDir=installer
OutputBaseFilename=MoonWalk_Setup
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
UsePreviousAppDir=yes
UsePreviousGroup=yes
DisableProgramGroupPage=yes
DisableWelcomePage=no
CloseApplications=yes
CloseApplicationsFilter=*.exe,*.dll,*.pyd
RestartApplications=no
VersionInfoVersion={#AppVersion}

[InstallDelete]
; The onedir bundle owns _internal. Inno closes processes using it before cleanup.
Type: filesandordirs; Name: "{app}\_internal"; Check: IsUpgradeDirectory

[Files]
#ifdef PublicRelease
Source: "dist\MoonWalk\*"; DestDir: "{app}"; Excludes: "\_internal\credentials.json,\_internal\token.json"; Flags: ignoreversion recursesubdirs createallsubdirs
#else
Source: "dist\MoonWalk\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
#endif

[Icons]
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"

[Code]
const
  UninstallKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{{#UpgradeId}}_is1';

var
  InstalledPath, InstalledVersion, ActionTitle, VersionSummary: String;

procedure InitializeWizard;
var
  RegistryRoot, ButtonExpansion: Integer;
begin
  if Is64BitInstallMode then
    RegistryRoot := HKLM64
  else
    RegistryRoot := HKLM32;

  if not RegQueryStringValue(RegistryRoot, UninstallKey, 'Inno Setup: App Path', InstalledPath) then
    RegQueryStringValue(RegistryRoot, UninstallKey, 'InstallLocation', InstalledPath);
  if InstalledPath <> '' then
  begin
    ActionTitle := 'Update {#AppName}';
    WizardForm.DirEdit.Text := InstalledPath;
    if not RegQueryStringValue(RegistryRoot, UninstallKey, 'DisplayVersion', InstalledVersion) then
      InstalledVersion := 'Unknown';
  end
  else
  begin
    ActionTitle := 'Install {#AppName}';
    InstalledVersion := 'Not installed';
  end;

  VersionSummary := 'Current version: ' + InstalledVersion + #13#10 +
    'Version to install: {#AppVersion}';
  WizardForm.Caption := ActionTitle;
  WizardForm.WelcomeLabel1.Caption := ActionTitle;
  WizardForm.WelcomeLabel2.Caption := VersionSummary;
  ButtonExpansion := ScaleX(120) - WizardForm.NextButton.Width;
  if ButtonExpansion > 0 then
  begin
    WizardForm.NextButton.Left := WizardForm.NextButton.Left - ButtonExpansion;
    WizardForm.NextButton.Width := WizardForm.NextButton.Width + ButtonExpansion;
    WizardForm.BackButton.Left := WizardForm.BackButton.Left - ButtonExpansion;
  end;
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := (InstalledPath <> '') and (PageID = wpSelectDir);
end;

function IsUpgradeDirectory: Boolean;
begin
  Result := (InstalledPath <> '') and
    (CompareText(RemoveBackslashUnlessRoot(ExpandConstant('{app}')),
                 RemoveBackslashUnlessRoot(InstalledPath)) = 0);
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = wpReady then
  begin
    WizardForm.PageNameLabel.Caption := ActionTitle;
    WizardForm.NextButton.Caption := ActionTitle;
  end;
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo,
  MemoTypeInfo, MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
begin
  Result := VersionSummary + NewLine + NewLine + MemoDirInfo + NewLine + MemoGroupInfo;
end;
