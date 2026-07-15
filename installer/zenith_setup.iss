; Inno Setup script for Zenith Business ERP
; Builds a Windows installer that installs the app into Program Files while
; keeping all customer data under ProgramData. Uninstall PRESERVES customer
; data unless the user explicitly ticks the data-removal task.

#define AppName "Zenith Business ERP"
#define AppVersion "1.0.0"
#define AppPublisher "Zenith Software"
#define AppExeName "ZenithBusinessERP.exe"
#define DataDir "{commonappdata}\Zenith Business ERP"

[Setup]
AppId={{9C4B7F2E-0E1A-4E2B-9A7C-ZENITHERP0001}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\Zenith Business ERP
DefaultGroupName={#AppName}
OutputBaseFilename=ZenithBusinessERP-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
WizardStyle=modern
; Do not uninstall over a running instance.
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
; Dari/Farsi is supported inside the app; installer UI uses English + Persian.
Name: "persian"; MessagesFile: "compiler:Languages\Persian.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"
; OFF by default: removing customer data is an explicit, opt-in choice.
Name: "removedata"; Description: "Also remove ALL business data (databases, backups, attachments) on uninstall"; GroupDescription: "Data removal:"; Flags: unchecked

[Files]
; The PyInstaller COLLECT output directory.
Source: "..\dist\ZenithBusinessERP\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Dirs]
; Create the writable data tree with permissive ACLs so all users can run.
Name: "{#DataDir}"; Permissions: users-modify
Name: "{#DataDir}\Data"; Permissions: users-modify
Name: "{#DataDir}\Backups"; Permissions: users-modify
Name: "{#DataDir}\Attachments"; Permissions: users-modify
Name: "{#DataDir}\Logs"; Permissions: users-modify
Name: "{#DataDir}\Config"; Permissions: users-modify
Name: "{#DataDir}\License"; Permissions: users-modify

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Launch {#AppName}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Only remove the data tree when the user explicitly opted in.
Type: filesandordirs; Name: "{#DataDir}"; Tasks: removedata

[Messages]
; Reassure the user that data is preserved by default.
ConfirmUninstall=Uninstalling %1 will remove the program but WILL KEEP your business data, backups and licence unless you selected the data-removal option. Continue?
