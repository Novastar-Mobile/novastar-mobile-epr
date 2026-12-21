; NOVASTAR MOBILE ERP v5.0 — Professional Windows Installer (Inno Setup 6)
#define MyAppName "NOVASTAR MOBILE ERP"
#define MyAppVersion "5.1.0"
#define MyAppPublisher "NOVASTAR MOBILE - Abu Dhabi"
#define MyAppExeName "NovastarMobileERP.exe"

[Setup]
AppId={{8F4C2E9A-7B1D-4E63-9C5A-202612215000}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName=D:\NovastarMobileERP\App
DisableDirPage=no
DefaultGroupName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
SetupIconFile=novastar.ico
OutputDir=dist_installer
OutputBaseFilename=NovastarMobileERP_Setup_v5.1
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a Desktop shortcut"; GroupDescription: "Additional icons:"

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "novastar.ico"; DestDir: "{app}"; Flags: ignoreversion

[Dirs]
Name: "D:\NovastarMobileERP\Data"; Flags: uninsneveruninstall
Name: "D:\NovastarMobileERP\Backups"; Flags: uninsneveruninstall

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\novastar.ico"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\novastar.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
