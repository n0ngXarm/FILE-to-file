[Setup]
AppId=n0ngXarm.FILEtoFile
AppName=FILE-to-file
AppVersion=1.2.0
AppPublisher=n0ngXarm
AppPublisherURL=https://github.com/n0ngXarm/FILE-to-file
DefaultDirName={localappdata}\Programs\FILE-to-file
DefaultGroupName=FILE-to-file
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
DisableProgramGroupPage=yes
OutputDir=..\dist\installer
OutputBaseFilename=FILE-to-file-1.2.0-windows-x64-setup
SetupIconFile=..\assets\app.ico
UninstallDisplayIcon={app}\FILEtoFile.exe
LicenseFile=..\LICENSE
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
RestartApplications=no
WizardStyle=modern
[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked
[Files]
Source: "..\dist\FILEtoFile\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\FILE-to-file"; Filename: "{app}\FILEtoFile.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\FILE-to-file"; Filename: "{app}\FILEtoFile.exe"; Tasks: desktopicon
Name: "{usersendto}\FILE-to-file"; Filename: "{app}\FILEtoFile.exe"; WorkingDir: "{app}"
[Run]
Filename: "{app}\FILEtoFile.exe"; Description: "Open FILE-to-file"; Flags: nowait postinstall skipifsilent
