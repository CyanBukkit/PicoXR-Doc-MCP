@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ====================================
echo  Build Pico XR Docs MCP EXE
echo ====================================

where conda >nul 2>nul
if errorlevel 1 (
    echo [ERROR] conda not found. Build machine needs conda/Python, but target users do not.
    pause
    exit /b 1
)

call conda env list | findstr /R /C:"^mcpmaker[ ]" /C:"^mcpmaker\*" >nul
if errorlevel 1 (
    echo [INFO] Creating conda environment mcpmaker...
    call conda create -y -n mcpmaker python=3.11
    if errorlevel 1 goto :error
)

call conda run --no-capture-output -n mcpmaker python build_exe.py
if errorlevel 1 goto :error

echo.
echo [OK] Built: dist\pico-xr-docs-mcp.exe
echo Use this in MCP config:
echo   command: %CD%\dist\pico-xr-docs-mcp.exe
echo   args: []
pause
exit /b 0

:error
echo.
echo [ERROR] Build failed.
pause
exit /b 1
