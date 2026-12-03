@echo off
where cl >nul 2>nul
if errorlevel 1 exit /b 1
cl /nologo /c /O2 /GS- /Gy- /GR- /Zl /FAs /FAcs /Fareconcile.asm reconcile.cpp
