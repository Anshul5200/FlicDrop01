[Setup]
AppName=FlickDrop
AppVersion=1.0
AppPublisher=Anshul Sharma
DefaultDirName={localappdata}\Programs\FlickDrop
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputDir=out
OutputBaseFilename=FlickDrop-Setup
SetupIconFile=laptop\logo.ico
UninstallDisplayIcon={app}\FlickDrop.exe

[Files]
Source: "laptop\dist\FlickDrop.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\FlickDrop"; Filename: "{app}\FlickDrop.exe"
Name: "{autodesktop}\FlickDrop"; Filename: "{app}\FlickDrop.exe"

[Run]
Filename: "{app}\FlickDrop.exe"; Description: "Open FlickDrop"; Flags: nowait postinstall skipifsilent
