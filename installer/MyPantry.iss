; Instalador do MyPantry (Inno Setup 6). Gere com:  build_installer.bat
; Pré-requisito: já ter rodado build.bat (cria a pasta dist\MyPantry).

#define AppName "MyPantry"
#define AppVersion "1.0.0"
#define AppExe "MyPantry.exe"

[Setup]
AppId={{B7C5A1D2-3E4F-4A6B-9C1D-5E8F7A2B3C4D}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=MyPantry
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
; Instala só para o usuário atual (não pede senha de administrador)
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\installer_output
OutputBaseFilename=MyPantry-Setup
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar um atalho na Área de Trabalho"; GroupDescription: "Atalhos:"

[Files]
Source: "..\dist\MyPantry\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Abrir o MyPantry agora"; Flags: nowait postinstall skipifsilent

; Os dados (despensa.json) ficam em %APPDATA%\MyPantry e NÃO são apagados ao desinstalar.

[Code]
const
  WebView2Key = 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';

function HasWebView2(): Boolean;
var
  Version: String;
begin
  Result := False;
  if RegQueryStringValue(HKLM32, WebView2Key, 'pv', Version) then
    Result := (Version <> '') and (Version <> '0.0.0.0');
  if (not Result) and RegQueryStringValue(HKCU, WebView2Key, 'pv', Version) then
    Result := (Version <> '') and (Version <> '0.0.0.0');
end;

function InitializeSetup(): Boolean;
var
  ErrorCode: Integer;
begin
  Result := True;
  if not HasWebView2() then
  begin
    if MsgBox('O MyPantry precisa do componente "Microsoft Edge WebView2 Runtime", que não foi encontrado neste computador.' + #13#10#13#10 +
              'Deseja abrir a página de download agora? Você pode instalá-lo e depois continuar esta instalação.',
              mbInformation, MB_YESNO) = IDYES then
      ShellExec('open', 'https://go.microsoft.com/fwlink/p/?LinkId=2124703', '', '', SW_SHOWNORMAL, ewNoWait, ErrorCode);
  end;
end;
