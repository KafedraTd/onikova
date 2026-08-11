@echo off
cd /d "%~dp0.."
pyinstaller build\ksy_server.spec --noconfirm
pyinstaller build\ksy_client.spec --noconfirm
echo.
echo Build done: dist\KSY-Server and dist\KSY-Client
pause