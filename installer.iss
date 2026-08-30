; 音频工具箱 — Inno Setup 安装脚本
; 编译: ISCC installer.iss

#define MyAppName "音频工具箱"
#define MyAppVersion "1.0.0"
#define MyAppExeName "audio-toolbox.exe"

[Setup]
AppId={{8B2F6E4A-1C3D-4E5F-9A7B-2D4C6E8F0A1B}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=nero
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
; 安装到 Program Files 需要管理员权限
PrivilegesRequired=admin
CloseApplications=yes
RestartApplications=no
OutputDir=release
; 文件名必须用 ASCII：中文名在上传 Release 资产时会被净化成 "-.-"
; -win-x64 与 ArchitecturesAllowed 保持一致
OutputBaseFilename=AudioToolbox-Setup-{#MyAppVersion}-win-x64
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ShowLanguageDialog=no
SetupIconFile=assets\app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "chinesesimplified"; MessagesFile: "installer\ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "addpath"; Description: "将程序目录添加到用户 PATH 环境变量"; GroupDescription: "环境变量:"; Flags: unchecked

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\ncmdump.exe"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "dist\ffmpeg.exe"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "README.md"; DestDir: "{app}"; DestName: "README.txt"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "启动 {#MyAppName}"; Flags: nowait postinstall skipifsilent

[Code]
const
  WM_SETTINGCHANGE = $001A;
  SMTO_NORMAL = $0000;

function SendMessageTimeout(hWnd, Msg, wParam: LongWord; lParam: String;
  fuFlags, uTimeout: LongWord; var lpdwResult: LongWord): LongWord;
  external 'SendMessageTimeoutW@user32.dll stdcall';

procedure BroadcastEnvironmentChange;
var
  Res: LongWord;
begin
  SendMessageTimeout(HWND_BROADCAST, WM_SETTINGCHANGE, 0, 'Environment',
    SMTO_NORMAL, 5000, Res);
end;

function AddToUserPath(const Dir: String): Boolean;
var
  OldPath, NewPath: String;
begin
  Result := False;
  if RegQueryStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', OldPath) then
  begin
    if Pos(';' + Uppercase(Dir) + ';', ';' + Uppercase(OldPath) + ';') > 0 then
      Exit; { 已存在 }
    if OldPath = '' then
      NewPath := Dir
    else
      NewPath := OldPath + ';' + Dir;
  end
  else
    NewPath := Dir;
  Result := RegWriteStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', NewPath);
  if Result then
    BroadcastEnvironmentChange;
end;

function RemoveFromUserPath(const Dir: String): Boolean;
var
  PathStr, NewPath: String;
  P, L: Integer;
begin
  Result := False;
  if not RegQueryStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', PathStr) then
    Exit;
  P := Pos(Uppercase(Dir), Uppercase(PathStr));
  if P = 0 then
    Exit;
  L := Length(Dir);
  NewPath := PathStr;
  Delete(NewPath, P, L);
  if (P <= Length(NewPath)) and (Copy(NewPath, P, 1) = ';') then
    Delete(NewPath, P, 1)
  else if (P > 1) and (Copy(NewPath, P - 1, 1) = ';') then
    Delete(NewPath, P - 1, 1);
  Result := RegWriteStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', NewPath);
  if Result then
    BroadcastEnvironmentChange;
end;

// 安装后将 {app} 追加到用户 PATH
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('addpath') then
    AddToUserPath(ExpandConstant('{app}'));
end;

// 卸载时从用户 PATH 移除 {app}
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    RemoveFromUserPath(ExpandConstant('{app}'));
end;
