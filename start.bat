@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ====================================
echo  Pico XR Docs MCP - HTTP Mode
echo ====================================
echo.
echo 这个脚本只用于 HTTP MCP。
echo 如果你用 Claude Code / Claude Desktop 的 stdio MCP，
echo 不要双击 exe，请在 MCP 配置里填写：
echo   %CD%\dist\pico-xr-docs-mcp.exe
echo.
echo HTTP 地址：
echo   http://127.0.0.1:8000/mcp
echo.
echo 保持这个窗口打开；关闭窗口即停止服务。
echo.

dist\pico-xr-docs-mcp.exe --host 127.0.0.1 --port 8000

echo.
echo [已停止] 如果不是你主动关闭，请把上面的错误信息发给维护者。
pause
