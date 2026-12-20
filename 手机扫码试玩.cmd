@echo off
chcp 65001 >nul
title Fog Harbor - Mobile preview
python -B -X utf8 "%~dp0web-src\tools\share.py"
if errorlevel 1 pause
