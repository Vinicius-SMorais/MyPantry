@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ============================================
echo   MyPantry - gerando executavel (.exe)
echo ============================================
echo.
echo [1/5] Preparando ambiente e dependencias...
call setup_env.bat build
if errorlevel 1 ( pause & exit /b 1 )

echo.
echo [2/5] Verificando icone (assets\icon.ico)...
if not exist assets\icon.ico python tools\svg_to_ico.py

echo.
echo [3/5] Empacotando com PyInstaller...
python -m PyInstaller --noconfirm --clean --windowed --name MyPantry ^
  --icon assets\icon.ico ^
  --add-data "web;web" --add-data "assets;assets" ^
  --collect-all webview --collect-all pythonnet --collect-all clr_loader --collect-data tzdata ^
  main.py
if errorlevel 1 ( echo [ERRO] Falha no PyInstaller. & pause & exit /b 1 )

echo.
echo [4/5] Criando atalho na Area de Trabalho...
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\MyPantry.lnk'); $s.TargetPath='%~dp0dist\MyPantry\MyPantry.exe'; $s.WorkingDirectory='%~dp0dist\MyPantry'; $s.IconLocation='%~dp0assets\icon.ico'; $s.Save()"

echo.
echo [5/5] Criando pacote portatil (MyPantry-portatil.zip)...
powershell -NoProfile -Command "Compress-Archive -Path '%~dp0dist\MyPantry' -DestinationPath '%~dp0MyPantry-portatil.zip' -Force"

echo.
echo Pronto!  Executavel: dist\MyPantry\MyPantry.exe
echo Para INSTALAR em outro computador, rode tambem o build_installer.bat.
echo Seus dados ficam em: %%APPDATA%%\MyPantry\despensa.json
pause
