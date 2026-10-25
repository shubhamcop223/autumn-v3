[Setup]
AppId=Autumn.Reporting.Preview
AppName=Autumn Reporting Preview
AppVersion=4.0.0
DefaultDirName={localappdata}\Programs\Autumn
DefaultGroupName=Autumn
PrivilegesRequired=lowest
OutputDir=..\dist\installer
OutputBaseFilename=Autumn-Setup-4.0
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\Desktop\Autumn.exe
[Files]
Source: "..\dist\Autumn\*"; DestDir: "{app}\Desktop"; Flags: recursesubdirs createallsubdirs
Source: "..\dist\AutumnServer\*"; DestDir: "{app}\Server"; Flags: recursesubdirs createallsubdirs
Source: "..\dist\AutumnDICOM\*"; DestDir: "{app}\DICOM"; Flags: recursesubdirs createallsubdirs
Source: "..\DEPLOYMENT.md"; DestDir: "{app}"
[Icons]
Name: "{group}\Autumn Desktop Preview"; Filename: "{app}\Desktop\Autumn.exe"
Name: "{group}\Deployment Guide"; Filename: "{app}\DEPLOYMENT.md"
