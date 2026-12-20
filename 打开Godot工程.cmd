@echo off
chcp 65001 >nul
setlocal
set "EDITOR=%~dp0dev\tools\godot\Godot_v4.7.2-stable_win64.exe"
set "PROJECT=%~dp0godot"
if not exist "%EDITOR%" goto missing
if not exist "%PROJECT%\project.godot" goto missing
start "Fog Harbor - Godot" "%EDITOR%" --editor --path "%PROJECT%"
exit /b 0
:missing
echo 请确认当前目录下有 dev\tools\godot 中的编辑器和 godot\project.godot 工程。
pause
exit /b 1
