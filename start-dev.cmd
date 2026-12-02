@echo off
rem Runs the app in Chrome in debug mode, against the local emulators, so code changes show up without
rem a 5-minute release build. Start the emulators first (start-local.cmd).
rem
rem In this window: r = hot reload (keeps your place), R = hot restart, q = quit.
rem In VS Code with the Flutter extension, use Run and Debug (F5) instead: it reloads on every save.

cd /d "%~dp0app"
curl.exe -s -o nul http://127.0.0.1:8180
if errorlevel 1 (
  echo The emulators aren't running. Start them with start-local.cmd first.
  pause
  exit /b 1
)
"%USERPROFILE%\dev\flutter\bin\flutter.bat" run -d chrome --web-port 5003
