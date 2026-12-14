@echo off
chcp 65001 >nul
rem Prepara o ambiente Python do projeto. Uso:  call setup_env.bat [build]
cd /d "%~dp0"

rem --- escolhe um Python com pacotes prontos para o pywebview (3.12 e o mais seguro) ---
set "PY="
for %%V in (3.12 3.11 3.13 3.10) do (
  if not defined PY (
    py -%%V -c "import sys" >nul 2>nul
    if not errorlevel 1 set "PY=py -%%V"
  )
)
if not defined PY (
  python -c "import sys" >nul 2>nul
  if errorlevel 1 (
    echo [ERRO] Python nao encontrado.
    echo Instale o Python 3.12 de 64 bits em https://www.python.org/downloads/
    echo e marque a opcao "Add python.exe to PATH" durante a instalacao.
    exit /b 1
  )
  set "PY=python"
)
echo Usando:
%PY% --version

rem --- ambiente virtual: recria se estiver quebrado (ex.: pasta .venv copiada de outro PC) ---
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import sys" >nul 2>nul
  if errorlevel 1 (
    echo Ambiente virtual invalido, provavelmente copiado de outro computador. Recriando...
    rmdir /s /q .venv
  )
)
if not exist ".venv\Scripts\python.exe" (
  %PY% -m venv .venv
  if errorlevel 1 (
    echo [ERRO] Nao foi possivel criar o ambiente virtual.
    exit /b 1
  )
)
call ".venv\Scripts\activate.bat"

python -c "import struct,sys; sys.exit(0 if struct.calcsize('P')*8==64 else 1)"
if errorlevel 1 (
  echo [ERRO] Este Python e de 32 bits. Instale o Python de 64 bits.
  exit /b 1
)
python -c "import sys; print('Python', sys.version.split()[0], '- 64 bits')"

echo.
echo Instalando dependencias...
python -m pip install --upgrade pip
python -m pip install --prefer-binary -r requirements.txt
if errorlevel 1 goto :piperr
if /i "%~1"=="build" (
  python -m pip install --prefer-binary -r requirements-build.txt
  if errorlevel 1 goto :piperr
)
exit /b 0

:piperr
echo.
echo [ERRO] Falha ao instalar as dependencias. Causas mais comuns:
echo   1. Python muito novo. Use o Python 3.12 de 64 bits: o pywebview depende de pacotes
echo      que podem nao existir ainda para as versoes mais recentes do Python.
echo   2. Sem internet, ou proxy / antivirus bloqueando o pip.
echo   3. Pasta do projeto em local protegido ou com caminho muito longo. Copie para C:\MyPantry.
echo Role a tela para cima e leia a mensagem de erro do pip, logo acima.
exit /b 1
