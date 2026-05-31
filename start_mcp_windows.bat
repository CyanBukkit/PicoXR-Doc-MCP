@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

cd /d "%~dp0"

echo ====================================
echo  Pico XR 文档 MCP 一键启动
echo ====================================
echo.

where conda >nul 2>nul
if errorlevel 1 (
    echo [错误] 未找到 conda。
    echo 请先安装 Miniconda 或 Anaconda，然后重新打开终端运行本脚本。
    pause
    exit /b 1
)

call conda env list | findstr /R /C:"^mcpmaker[ ]" /C:"^mcpmaker\*" >nul
if errorlevel 1 (
    echo [INFO] 创建 conda 环境 mcpmaker...
    call conda create -y -n mcpmaker python=3.11
    if errorlevel 1 goto :error
)

echo [INFO] 安装/检查依赖...
call conda run -n mcpmaker python -m pip install -r requirements.txt
if errorlevel 1 goto :error

call conda run -n mcpmaker python -m playwright install chromium
if errorlevel 1 goto :error

if not exist "data\pico_docs_full.json" (
    echo [INFO] 未找到文档数据，开始爬取 Pico 文档...
    echo [INFO] 首次运行可能需要较长时间。
    set CRAWL4_AI_BASE_DIRECTORY=%CD%
    call conda run -n mcpmaker python crawl_docs_v3.py
    if errorlevel 1 goto :error
)

echo.
echo [OK] MCP 服务器即将启动（stdio 模式）。
echo [提示] 用于 Claude Desktop / WorkBuddy 时，请将 mcp_config.json 中 command 改为 conda，args 使用：
echo        run -n mcpmaker python %CD%\server.py
echo.
call conda run -n mcpmaker python server.py
exit /b %errorlevel%

:error
echo.
echo [错误] 启动失败，请把上面的错误信息发给 AI 助手排查。
pause
exit /b 1
