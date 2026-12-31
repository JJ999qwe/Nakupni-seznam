@echo off
rem Spusti hru samostatne, bez editoru: scena se kresli jen jednou a zbyde vic pameti grafiky.
rem Pred spustenim zavrete editor Klani. Hru ukoncite klavesou Alt+F4.
setlocal
set "UE="
for /f "tokens=2,*" %%a in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul ^| find "InstalledDirectory"') do set "UE=%%b"
if not exist "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" (echo Unreal Engine 5.9 nenalezen. & pause & exit /b 1)
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Klani.uproject" /Game/Klani/Arena -game -fullscreen -nosplash
