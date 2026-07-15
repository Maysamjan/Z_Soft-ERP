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

[Code]
{ Custom wizard pages: language, business category and exact profile. The
  selection is written to Config\install_profile.json, which the app reads on
  first launch to pre-fill / drive first-run setup. }

var
  LangPage: TInputOptionWizardPage;
  CategoryPage: TInputOptionWizardPage;
  ProfilePage: TInputOptionWizardPage;
  BackupPage: TInputDirWizardPage;

const
  CAT_RETAIL = 0; CAT_FOOD = 1; CAT_REPAIR = 2; CAT_EDU = 3;

procedure InitializeWizard;
begin
  LangPage := CreateInputOptionPage(wpSelectDir,
    'Language', 'Select the application language',
    'This can be changed later inside the application.', True, False);
  LangPage.Add('Dari (دری)');
  LangPage.Add('English');
  LangPage.SelectedValueIndex := 0;

  CategoryPage := CreateInputOptionPage(LangPage.ID,
    'Business Category', 'Select your business category',
    'Only modules for the chosen business type will be enabled.', True, False);
  CategoryPage.Add('Shops, Retail and Wholesale');
  CategoryPage.Add('Restaurant and Food');
  CategoryPage.Add('Repair and Technical Services');
  CategoryPage.Add('Education and Training');
  CategoryPage.SelectedValueIndex := 0;

  ProfilePage := CreateInputOptionPage(CategoryPage.ID,
    'Business Profile', 'Select your exact business type', '', True, False);

  BackupPage := CreateInputDirPage(ProfilePage.ID,
    'Backup Folder', 'Where should automatic backups be stored?',
    'You can change this later in Settings.', False, '');
  BackupPage.Add('Backup folder');
  BackupPage.Values[0] := ExpandConstant('{commonappdata}\Zenith Business ERP\Backups');
end;

procedure FillProfiles(Cat: Integer);
begin
  ProfilePage.CheckListBox.Items.Clear;
  case Cat of
    CAT_RETAIL: begin
      ProfilePage.Add('Grocery Store|GROCERY_STORE');
      ProfilePage.Add('Supermarket|SUPERMARKET');
      ProfilePage.Add('Food Wholesale|FOOD_WHOLESALE');
      ProfilePage.Add('Mobile Phone Shop|MOBILE_SHOP');
      ProfilePage.Add('Mobile Accessories|MOBILE_ACCESSORIES');
      ProfilePage.Add('Computer Shop|COMPUTER_SHOP');
      ProfilePage.Add('Electrical Supplies|ELECTRICAL_SHOP');
      ProfilePage.Add('Electronics Shop|ELECTRONICS_SHOP');
      ProfilePage.Add('Clothing Shop|CLOTHING_SHOP');
      ProfilePage.Add('Shoe Shop|SHOE_SHOP');
      ProfilePage.Add('Auto Parts Shop|AUTO_PARTS_SHOP');
      ProfilePage.Add('Tire Shop|TIRE_SHOP');
      ProfilePage.Add('Lubricants & Parts|LUBRICANTS_PARTS_SHOP');
      ProfilePage.Add('Building Materials|BUILDING_MATERIALS_SHOP');
    end;
    CAT_FOOD: begin
      ProfilePage.Add('Restaurant|RESTAURANT');
      ProfilePage.Add('Fast Food|FAST_FOOD');
      ProfilePage.Add('Coffee Shop|COFFEE_SHOP');
      ProfilePage.Add('Hotel with Restaurant|HOTEL_RESTAURANT');
      ProfilePage.Add('Food Delivery|FOOD_DELIVERY');
    end;
    CAT_REPAIR: begin
      ProfilePage.Add('Mobile Repair|MOBILE_REPAIR');
      ProfilePage.Add('Computer Repair|COMPUTER_REPAIR');
      ProfilePage.Add('Electrical Appliance Repair|ELECTRICAL_REPAIR');
    end;
    CAT_EDU: begin
      ProfilePage.Add('School|SCHOOL');
      ProfilePage.Add('Private University|PRIVATE_UNIVERSITY');
      ProfilePage.Add('Language Center|LANGUAGE_CENTER');
      ProfilePage.Add('Training Center|TRAINING_CENTER');
      ProfilePage.Add('Computer Course Center|COMPUTER_COURSE');
      ProfilePage.Add('Kankor Center|KANKOR_CENTER');
      ProfilePage.Add('Kindergarten|KINDERGARTEN');
      ProfilePage.Add('Darul Uloom|DARUL_ULUM');
      ProfilePage.Add('Vocational Center|VOCATIONAL_CENTER');
    end;
  end;
  ProfilePage.SelectedValueIndex := 0;
end;

function SplitCode(const S: String): String;
var P: Integer;
begin
  P := Pos('|', S);
  if P > 0 then Result := Copy(S, P + 1, Length(S)) else Result := S;
end;

procedure WriteInstallProfile;
var
  Dir, Json, Code, Lang, Cat: String;
begin
  Dir := ExpandConstant('{commonappdata}\Zenith Business ERP\Config');
  ForceDirectories(Dir);
  Code := SplitCode(ProfilePage.CheckListBox.Items[ProfilePage.SelectedValueIndex]);
  if LangPage.SelectedValueIndex = 0 then Lang := 'fa' else Lang := 'en';
  case CategoryPage.SelectedValueIndex of
    CAT_RETAIL: Cat := 'retail';
    CAT_FOOD: Cat := 'food';
    CAT_REPAIR: Cat := 'repair';
    CAT_EDU: Cat := 'education';
  end;
  Json := '{' + #13#10 +
    '  "profile_code": "' + Code + '",' + #13#10 +
    '  "category": "' + Cat + '",' + #13#10 +
    '  "language": "' + Lang + '",' + #13#10 +
    '  "backup_dir": "' + BackupPage.Values[0] + '"' + #13#10 +
    '}';
  SaveStringToFile(Dir + '\install_profile.json', Json, False);
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = CategoryPage.ID then
    FillProfiles(CategoryPage.SelectedValueIndex)
  else if (ProfilePage <> nil) and (CurPageID = ProfilePage.ID)
          and (ProfilePage.CheckListBox.Items.Count = 0) then
    FillProfiles(CategoryPage.SelectedValueIndex);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    WriteInstallProfile;
end;
