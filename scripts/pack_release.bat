@echo off
REM Pack Director release zip from dist\ after build_exe.bat
setlocal
cd /d "%~dp0.."

if not exist "shared\version.py" (
  echo shared\version.py not found
  exit /b 1
)

for /f "tokens=2 delims== " %%A in ('findstr /B "APP_VERSION" shared\version.py') do set VER=%%~A
set VER=%VER:"=%
if "%VER%"=="" (
  echo Cannot read APP_VERSION
  exit /b 1
)

if not exist "dist\KSY-Server\KSY-Server.exe" (
  echo Build server first: scripts\build_exe.bat
  exit /b 1
)
if not exist "dist\KSY-Client\KSY-Client.exe" (
  echo Build client first: scripts\build_exe.bat
  exit /b 1
)

set OUTDIR=dist\release
set NAME=KSY-Manager-Director-%VER%
set STAGE=%OUTDIR%\%NAME%
if exist "%STAGE%" rmdir /s /q "%STAGE%"
mkdir "%STAGE%\KSY-Server"
mkdir "%STAGE%\KSY-Client"

xcopy /E /I /Y "dist\KSY-Server\*" "%STAGE%\KSY-Server\" >nul
xcopy /E /I /Y "dist\KSY-Client\*" "%STAGE%\KSY-Client\" >nul

> "%STAGE%\README-UPDATE.txt" (
  echo KSY Manager v%VER% — пакет для директора
  echo.
  echo 1. Остановите старый KSY-Server.exe
  echo 2. Сделайте копию %%USERPROFILE%%\.ksy_manager\
  echo 3. Распакуйте этот архив поверх папки программы
  echo 4. Запустите KSY-Server\KSY-Server.exe, затем KSY-Client\KSY-Client.exe
  echo 5. База обновится сама при старте сервера
)

if exist "%OUTDIR%\%NAME%.zip" del /f /q "%OUTDIR%\%NAME%.zip"
powershell -NoProfile -Command "Compress-Archive -Path '%STAGE%\*' -DestinationPath '%OUTDIR%\%NAME%.zip' -Force"
echo.
echo Ready: %OUTDIR%\%NAME%.zip
echo Upload this zip to GitHub Release tag v%VER%
endlocal
