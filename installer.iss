; Inno Setup script - compile with Inno Setup 6 (https://jrsoftware.org/isinfo.php)
; Run AFTER:  pyinstaller goli.spec --noconfirm   (so dist\Goli\ exists)

#define MyAppName "Goli"
#define MyAppVersion "1.0.0"
#define MyAppExe "Goli.exe"

[Setup]
AppId={{0EF75C10-C822-4997-90AD-AC87E48A477C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
; Per-user install: no admin prompt, and the app can write next to itself if it must.
PrivilegesRequired=lowest
OutputDir=installer_output
OutputBaseFilename=Goli-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyAppExe}

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "dist\Goli\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExe}"; Description: "Launch Goli"; Flags: nowait postinstall skipifsilent
