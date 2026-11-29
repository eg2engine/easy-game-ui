@echo off
setlocal
rem Run from a private output directory. This only builds an embedding fragment.
if not defined VCToolsInstallDir call "D:\VS\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat" >nul
if errorlevel 1 exit /b 1
cl /nologo /c /W4 /O2 /Oi /GS- /GR- /Zl /EHs-c- "%~dp0PoolLock.cpp" "%~dp0LoadConfig.cpp"
if errorlevel 1 exit /b 1
lib /nologo /def:"%~dp0msvcr90.def" /machine:x86 /out:msvcr90-compat.lib
if errorlevel 1 exit /b 1
link /nologo /DLL /NOENTRY /NODEFAULTLIB /MACHINE:X86 /SAFESEH /OPT:REF /OPT:ICF /BASE:0x10000000 /DEF:"%~dp0PoolLock.def" /MAP:PoolLock.map /OUT:PoolLock.pe PoolLock.obj LoadConfig.obj msvcr90-compat.lib kernel32.lib user32.lib
exit /b %errorlevel%
