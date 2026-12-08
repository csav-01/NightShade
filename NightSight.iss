[Setup]
SetupIconFile=NightSight.ico
AppName=NightSight
AppVersion=1.2.2
DefaultDirName={localappdata}\Programs\NightSight
PrivilegesRequired=lowest
OutputBaseFilename=NightSight_Setup
UninstallDisplayIcon={app}\NightSight.exe
[Files]
Source: "dist\NightSight.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{userprograms}\NightSight"; Filename: "{app}\NightSight.exe"
