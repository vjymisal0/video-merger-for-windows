; Inno Setup script for VideoMerger
; Compile with:  iscc installer\VideoMerger.iss   (run from the project root)
; Produces:      installer\Output\VideoMergerSetup.exe

#define MyAppName "VideoMerger"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Vijay Misal"
#define MyAppURL "https://github.com/vjymisal0/video-merger-for-windows"
#define MyAppExeName "VideoMerger.exe"

[Setup]
; A unique AppId keeps upgrades/uninstall consistent across versions. Do not change it.
AppId={{9E705847-0B5C-43FC-B578-0C5B3359CB80}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
LicenseFile=LICENSE.txt
; Install per-machine if elevated, else per-user (no admin needed).
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=Output
OutputBaseFilename=VideoMergerSetup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupIconFile=..\src\assets\app.ico

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Bundle the entire one-folder PyInstaller build (exe + _internal + FFmpeg).
Source: "..\dist\VideoMerger\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
