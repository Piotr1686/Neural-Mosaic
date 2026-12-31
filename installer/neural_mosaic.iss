; Inno Setup recipe for the Windows installer.
;
;   ISCC /DAppVersion=5.7.0 installer\neural_mosaic.iss
;
; Build the program first (neural_mosaic.spec). Installs for the current user,
; so no administrator rights are needed. The user's photos and indexes are in
; %LOCALAPPDATA%\Neural-Mosaic, outside the program folder.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef Source
  #define Source "..\dist\Neural-Mosaic"
#endif

[Setup]
AppId={{B0B6B1C5-6D0B-4C0E-9A57-3B8C6A5E7F21}
AppName=Neural-Mosaic
AppVersion={#AppVersion}
AppPublisher=Piotr Łazowski
AppPublisherURL=https://github.com/Piotr1686/Neural-Mosaic
DefaultDirName={autopf}\Neural-Mosaic
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\LICENSE
SetupIconFile=..\assets\icon\app.ico
UninstallDisplayIcon={app}\Neural-Mosaic.exe
OutputDir=..\dist
OutputBaseFilename=Neural-Mosaic-{#AppVersion}-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "pl"; MessagesFile: "compiler:Languages\Polish.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[CustomMessages]
en.DeleteData=Also delete the downloaded photos, indexes, your added fonts and settings?%n%n%1
pl.DeleteData=Usunąć także pobrane zdjęcia, indeksy, dodane fonty i ustawienia?%n%n%1
de.DeleteData=Auch die heruntergeladenen Fotos, Indizes, hinzugefügten Schriften und Einstellungen löschen?%n%n%1
es.DeleteData=¿Eliminar también las fotos descargadas, los índices, las fuentes añadidas y los ajustes?%n%n%1

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"

[InstallDelete]
; An update must not leave modules of the previous version behind.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#Source}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Neural-Mosaic"; Filename: "{app}\Neural-Mosaic.exe"
Name: "{autodesktop}\Neural-Mosaic"; Filename: "{app}\Neural-Mosaic.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Neural-Mosaic.exe"; Description: "{cm:LaunchProgram,Neural-Mosaic}"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(Step: TUninstallStep);
var
  Data: String;
begin
  Data := ExpandConstant('{localappdata}\Neural-Mosaic');
  if (Step = usPostUninstall) and DirExists(Data) then
    { A silent uninstall answers No: photos are never deleted without asking. }
    if SuppressibleMsgBox(FmtMessage(CustomMessage('DeleteData'), [Data]),
        mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
      DelTree(Data, True, True, True);
end;
