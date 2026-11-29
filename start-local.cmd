@echo off
rem Starts the app on the local emulators, with this week's releases, and opens it in the browser.
rem Double-click it, or run start-local from the repo folder. See docs/firebase-build.md.
rem
rem Accounts, lists and releases are kept in emulator-data\ between runs. They're saved when the
rem emulators stop with Ctrl+C in their window. Closing the window with the X skips the save.

cd /d "%~dp0"

set IMPORT=
if exist emulator-data\firebase-export-metadata.json set IMPORT=--import=emulator-data

echo Starting the emulators in a new window...
start "Firebase emulators (Ctrl+C here to stop and save)" cmd /k firebase.cmd emulators:start --project demo-weekly-album-tracker --only auth,firestore,hosting %IMPORT% --export-on-exit=emulator-data

echo Waiting for Firestore...
:wait
curl.exe -s -o nul http://127.0.0.1:8080
if errorlevel 1 (
  timeout /t 2 /nobreak >nul
  goto wait
)
rem Hosting starts just after Firestore.
:waithosting
curl.exe -s -o nul http://127.0.0.1:5002
if errorlevel 1 (
  timeout /t 2 /nobreak >nul
  goto waithosting
)

echo Importing this week's releases...
set FIRESTORE_EMULATOR_HOST=127.0.0.1:8080
pushd functions
venv\Scripts\python.exe -m importer import
if errorlevel 1 echo The import didn't finish. The app still shows whatever was saved last time.
popd

start "" http://127.0.0.1:5002
echo.
echo The app is open at http://127.0.0.1:5002
echo To stop, press Ctrl+C in the emulator window, so your data is saved.
pause
