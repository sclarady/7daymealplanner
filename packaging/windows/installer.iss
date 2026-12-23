; Inno Setup recipe for the Windows installer. The version comes in from the build:  iscc /DAppVersion=1.2.1 installer.iss
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
[Setup]
AppId={{A6537EF4-DAB7-485E-959A-1927F9FB0C4F}
AppName=7 Day Meal Planner
AppVersion={#AppVersion}
AppPublisher=Shawn M. Clarady
AppPublisherURL=https://github.com/sclarady/7daymealplanner
AppSupportURL=https://github.com/sclarady/7daymealplanner/issues
DefaultDirName={autopf}\7 Day Meal Planner
DefaultGroupName=7 Day Meal Planner
DisableProgramGroupPage=yes
OutputDir=..\..\out
OutputBaseFilename=7DayMealPlanner-{#AppVersion}-Setup
SetupIconFile=7daymealplanner.ico
UninstallDisplayIcon={app}\7DayMealPlanner.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Put an icon on the desktop"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\..\dist\7DayMealPlanner\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\7 Day Meal Planner"; Filename: "{app}\7DayMealPlanner.exe"
Name: "{autodesktop}\7 Day Meal Planner"; Filename: "{app}\7DayMealPlanner.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\7DayMealPlanner.exe"; Description: "Start 7 Day Meal Planner now"; Flags: nowait postinstall skipifsilent
