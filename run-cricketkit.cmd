@echo off
setlocal
cd /d "%~dp0"
scala-cli run scala --main-class cricketkit.CricketKitApp
