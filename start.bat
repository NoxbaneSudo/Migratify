@echo off
chcp 65001 <nul >nul
title Migratify
cd /d "%~dp0"
set "VENV_PY=.venv\Scripts\python.exe"

if exist "%VENV_PY%" "%VENV_PY%" -c "" <nul >nul 2>&1 && goto deps

rem The "python" command may be the Microsoft Store stub, so actually run each candidate.
set "CHECK=import sys; sys.exit(sys.version_info < (3, 10))"
set "PY="
py -3 -c "%CHECK%" <nul >nul 2>&1 && set PY=py -3
if not defined PY python -c "%CHECK%" <nul >nul 2>&1 && set PY=python
if not defined PY for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do "%%D\python.exe" -c "%CHECK%" <nul >nul 2>&1 && set PY="%%D\python.exe"
if not defined PY goto nopython

echo First launch: preparing the environment... / Первый запуск: готовлю окружение...
%PY% -m venv --clear .venv <nul || goto failed

:deps
fc /b requirements.txt .venv\requirements.installed <nul >nul 2>&1 && goto run
"%VENV_PY%" -m pip install --disable-pip-version-check -r requirements.txt <nul || goto failed
copy /y requirements.txt .venv\requirements.installed >nul

:run
"%VENV_PY%" migrate.py
goto end

:nopython
echo.
echo Python 3.10+ was not found. / Python 3.10+ не найден.
echo Run this command, then start this file again:
echo Выполните эту команду и запустите файл ещё раз:
echo.
echo     winget install Python.Python.3.13
goto end

:failed
echo.
echo Setup failed, see the messages above. / Установка не удалась, смотрите сообщения выше.

:end
echo.
pause
