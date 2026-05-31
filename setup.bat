@echo off
echo ====================================
echo  安装 Pico MCP 服务器依赖
echo ====================================

set VENV=C:\Users\SmallXY\.workbuddy\binaries\python\envs\pico-mcp
set PYTHON_BASE=C:\Users\SmallXY\.workbuddy\binaries\python\versions\3.13.12\python.exe

:: 创建虚拟环境
if not exist "%VENV%\Scripts\python.exe" (
    echo 创建 Python 虚拟环境...
    "%PYTHON_BASE%" -m venv "%VENV%"
)

:: 安装依赖
echo 安装依赖包...
"%VENV%\Scripts\pip.exe" install crawl4ai mcp fastmcp

:: 安装 Playwright 浏览器
echo 安装 Playwright 浏览器（crawl4ai 需要）...
"%VENV%\Scripts\python.exe" -m playwright install chromium

echo.
echo [完成] 依赖安装成功！
echo 现在可以运行 start.bat 启动服务器
pause
