@echo off
setlocal
cd /d "%~dp0"

py -3.11 -c "import cricketkit.bridge" >nul 2>&1
if errorlevel 1 (
    echo CricketKit needs Python 3.11 available through the py launcher.
    echo Install Python 3.11, then run this launcher again.
    exit /b 1
)

scala-cli run scala --main-class cricketkit.CricketKitApp
