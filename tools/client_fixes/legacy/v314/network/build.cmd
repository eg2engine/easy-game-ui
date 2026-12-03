@echo off
cl /nologo /c /O2 /GS- /GR- /Zl Handshake.cpp
if errorlevel 1 exit /b 1
link /nologo /DLL /NOENTRY /MACHINE:X86 /NODEFAULTLIB /SAFESEH:NO /DYNAMICBASE /DEF:helper.def /OUT:helper.dll Handshake.obj kernel32.lib user32.lib ws2_32.lib
if errorlevel 1 exit /b 1
