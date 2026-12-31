@echo off
rem Spusti hru samostatne, bez editoru: scena se kresli jen jednou a zbyde vic pameti grafiky.
rem Pred spustenim zavrete editor Klani. Hru ukoncite klavesou Alt+F4.
rem Obraz se vymenuje presne jednou za dve obnoveni monitoru (165 Hz = 82,5 snimku), pohyb pak necuka.
setlocal
set "UE="
for /f "tokens=2,*" %%a in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul ^| find "InstalledDirectory"') do set "UE=%%b"
if not exist "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" (echo Unreal Engine 5.9 nenalezen. & pause & exit /b 1)
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Klani.uproject" /Game/Klani/Arena -game -fullscreen -nosplash -ExecCmds="r.VSync 1,rhi.SyncInterval 2,t.MaxFPS 0"
