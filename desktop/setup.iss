[Setup]
AppId=OolivoPDFDesktop
AppName=Oolivo PDF
AppVersion=2.0.0
AppPublisher=Oolivo Tecnologia
DefaultDirName={localappdata}\Programs\Oolivo PDF
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
MinVersion=10.0
OutputDir=out
OutputBaseFilename=Oolivo-PDF-Setup-2.0.0
SetupIconFile=oolivo.ico
UninstallDisplayIcon={app}\OolivoPDF.exe
WizardStyle=modern
ChangesAssociations=yes
Compression=lzma/fast
[Languages]
Name: "br"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
[Files]
Source: "dist\OolivoPDF\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{userprograms}\Oolivo PDF"; Filename: "{app}\OolivoPDF.exe"
Name: "{userdesktop}\Oolivo PDF"; Filename: "{app}\OolivoPDF.exe"
[Registry]
Root: HKCU; Subkey: "Software\Classes\Applications\OolivoPDF.exe"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "Oolivo PDF"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\OolivoPDF.exe\SupportedTypes"; ValueType: string; ValueName: ".pdf"; ValueData: ""
Root: HKCU; Subkey: "Software\Classes\Applications\OolivoPDF.exe\shell\open\command"; ValueType: string; ValueData: """{app}\OolivoPDF.exe"" ""%1"""
[Run]
Filename: "{app}\OolivoPDF.exe"; Description: "Abrir Oolivo PDF"; Flags: nowait postinstall skipifsilent

