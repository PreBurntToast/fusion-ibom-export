@echo off
setlocal EnableExtensions
title Interactive PCB BOM installer
echo.
echo  Interactive PCB BOM - add-in installer for Autodesk Fusion
echo  ==========================================================
echo.

rem The add-in folder must sit right next to this installer, which is how
rem the release zip is laid out once it's extracted.
set "SRC=%~dp0PcbIbomExport"
if not exist "%SRC%\PcbIbomExport.py" goto :notextracted

rem Fusion loads every add-in in its own AddIns folder automatically. Older
rem installs name the settings folder "Autodesk Fusion 360", newer ones
rem "Autodesk Fusion"; use whichever exists.
set "DEST="
if exist "%APPDATA%\Autodesk\Autodesk Fusion 360\API" set "DEST=%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns"
if not defined DEST if exist "%APPDATA%\Autodesk\Autodesk Fusion\API" set "DEST=%APPDATA%\Autodesk\Autodesk Fusion\API\AddIns"
if not defined DEST goto :nofusion

if not exist "%DEST%" mkdir "%DEST%"
echo  Installing to:
echo    %DEST%\PcbIbomExport
echo.

rem /MIR makes the installed copy match this one exactly, so running a newer
rem installer also updates an older install and removes leftover files.
robocopy "%SRC%" "%DEST%\PcbIbomExport" /MIR /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 goto :copyfailed

echo  Done!
echo.
echo  Restart Fusion. The add-in loads by itself: open a board in the PCB
echo  editor, go to the Utilities tab, and find the "Interactive PCB BOM"
echo  button in the ADD-INS panel.
tasklist /FI "IMAGENAME eq Fusion360.exe" 2>nul | find /I "Fusion360.exe" >nul && echo. && echo  Fusion is open right now - quit and reopen it to load this version.
goto :end

:notextracted
echo  Couldn't find the PcbIbomExport folder next to this installer.
echo.
echo  Extract the whole zip first: right-click it, choose "Extract All...",
echo  then run this installer from the extracted folder.
goto :end

:nofusion
echo  Couldn't find Fusion's settings folder. Looked for:
echo    %APPDATA%\Autodesk\Autodesk Fusion 360\API
echo    %APPDATA%\Autodesk\Autodesk Fusion\API
echo.
echo  Start Fusion once so it creates that folder, then run this again.
echo  Or install manually - see the README on GitHub.
goto :end

:copyfailed
echo  Copying failed. Close Fusion and try again. If it still fails, install
echo  manually - see the README on GitHub.

:end
echo.
pause
