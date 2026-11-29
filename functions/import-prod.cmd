@echo off
rem Imports this week's releases into the real Firebase project (weekly-album-tracker).
rem On the free Spark plan the scheduled import can't run, so run this once a week, ideally after Friday.
rem
rem It needs a service account key, once: Firebase console > Project settings > Service accounts >
rem Generate new private key. Save the file as functions\service-account.json. It's a password for your
rem database, so never commit or share it (.gitignore already leaves it out).

rem Works from the repo folder or from functions\: find the functions folder either way.
set "FUNCTIONS=%~dp0functions"
if exist "%~dp0importer\__main__.py" set "FUNCTIONS=%~dp0"
if "%FUNCTIONS:~-1%"=="\" set "FUNCTIONS=%FUNCTIONS:~0,-1%"

cd /d "%FUNCTIONS%"
if not exist service-account.json (
  echo functions\service-account.json is missing. See the top of this file for how to get it.
  pause
  exit /b 1
)
set FIRESTORE_EMULATOR_HOST=
set "GOOGLE_APPLICATION_CREDENTIALS=%FUNCTIONS%\service-account.json"
set GOOGLE_CLOUD_PROJECT=weekly-album-tracker
venv\Scripts\python.exe -m importer import
pause
