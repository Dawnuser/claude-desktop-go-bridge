@echo off
REM Claude Desktop Go Bridge launcher.
REM 1) Create go_key.txt next to this file with ONLY your oc_sk_... key (Notepad).
REM    Or: set OPENCODE_GO_API_KEY=oc_sk_... before running.
REM 2) Double-click this file. Keep the window open while using Claude Desktop.
REM 3) To change models, edit aliases.json, then close + reopen this window.
cd /d "%~dp0"
if not exist aliases.json (
  echo ERROR: aliases.json not found next to proxy.py. Re-download the repo.
  pause
  exit /b 1
)
if not exist go_key.txt (
  echo NOTE: go_key.txt not found. Create it with Notepad, paste ONLY your oc_sk_ key, save.
  echo You can still start the proxy - /v1/models works, but /v1/messages will return
  echo a 500 telling you to add the key.
  echo.
)
python proxy.py 8040
pause
