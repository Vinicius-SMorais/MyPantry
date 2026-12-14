@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ============================================
echo   MyPantry - gerando o INSTALADOR (Setup.exe)
echo ============================================

if not exist dist\MyPantry\MyPantry.exe (
  echo [ERRO] Rode primeiro o build.bat para criar dist\MyPantry.
  pause & exit /b 1
)

set "ISCC="
for %%P in ("%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" "%ProgramFiles%\Inno Setup 6\ISCC.exe" "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe") do (
  if exist %%P set "ISCC=%%~P"
)
if "%ISCC%"=="" (
  echo [ERRO] Inno Setup 6 nao encontrado.
  echo Baixe e instale gratuitamente em: https://jrsoftware.org/isdl.php
  echo Depois execute este arquivo novamente.
  pause & exit /b 1
)

"%ISCC%" installer\MyPantry.iss
if errorlevel 1 ( echo [ERRO] Falha ao gerar o instalador. & pause & exit /b 1 )

echo.
echo Pronto!  Instalador: installer_output\MyPantry-Setup.exe
echo Copie SOMENTE esse arquivo para o outro computador e de duplo clique.
pause
