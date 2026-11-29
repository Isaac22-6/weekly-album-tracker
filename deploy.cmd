@echo off
rem Builds the app for the real Firebase project and puts it online, with the security rules and indexes.
rem Double-click it, or run deploy from the repo folder. Needs `firebase login` once.
rem
rem The production build goes to app\build\web-prod, so the local one in app\build\web (the emulators)
rem is left alone. firebase.prod.json is firebase.json without the emulators and the scheduled import,
rem which needs the Blaze plan.

cd /d "%~dp0app"
echo Building for weekly-album-tracker (a few minutes)...
call "%USERPROFILE%\dev\flutter\bin\flutter.bat" build web --no-wasm-dry-run --dart-define-from-file=firebase-prod.json --output "%~dp0app\build\web-prod"
if errorlevel 1 (
  echo The build failed, so nothing was deployed.
  pause
  exit /b 1
)

cd /d "%~dp0"
echo Deploying...
call firebase.cmd deploy --config firebase.prod.json --project weekly-album-tracker --only hosting,firestore
echo.
echo When it finishes, the app is at https://weekly-album-tracker.web.app
pause
