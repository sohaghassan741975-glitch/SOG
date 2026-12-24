[Setup]
AppName=ClipGenius AI PRO
AppVersion=0.1
DefaultDirName={autopf}\ClipGenius AI PRO
DefaultGroupName=ClipGenius AI PRO
OutputBaseFilename=ClipGenius_AI_PRO_Setup
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
[Files]
Source: "dist\ClipGenius\*"; DestDir: "{app}"; Flags: recursesubdirs
[Icons]
Name: "{group}\ClipGenius AI PRO"; Filename: "{app}\ClipGenius.exe"
Name: "{autodesktop}\ClipGenius AI PRO"; Filename: "{app}\ClipGenius.exe"
