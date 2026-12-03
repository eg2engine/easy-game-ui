@echo off
setlocal
cd /d "%~dp0"
where cl >nul 2>nul
if errorlevel 1 exit /b 1
if not exist candidate mkdir candidate
cl /nologo /std:c++17 /O2 /MT /W3 /EHsc /LD recovery.cpp /link /MACHINE:X86 /DYNAMICBASE /NXCOMPAT /DEF:recovery.def /OUT:candidate\EGDisplayRecovery.dll user32.lib d3d9.lib
