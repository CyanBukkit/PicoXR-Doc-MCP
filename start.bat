@echo off
echo ====================================
echo  Pico XR 开发文档 MCP 知识库服务器
echo ====================================

set PYTHON=C:\Users\SmallXY\.workbuddy\binaries\python\envs\pico-mcp\Scripts\python.exe
set SCRIPT_DIR=%~dp0

:: 检查虚拟环境
if not exist "%PYTHON%" (
    echo [错误] 虚拟环境不存在，请先运行 setup.bat
    pause
    exit /b 1
)

:: 检查数据文件
if not exist "%SCRIPT_DIR%data\pico_docs_full.json" (
    echo [警告] 文档数据未找到，开始爬取文档...
    echo 这可能需要 10-30 分钟，请耐心等待
    echo.
    set CRAWL4_AI_BASE_DIRECTORY=%SCRIPT_DIR%.
    "%PYTHON%" "%SCRIPT_DIR%crawl_docs_v3.py"
    if errorlevel 1 (
        echo [错误] 文档爬取失败
        pause
        exit /b 1
    )
    echo.
    echo [成功] 文档爬取完成！
)

:: 启动 MCP 服务器
echo 启动 MCP 服务器（stdio 模式）...
"%PYTHON%" "%SCRIPT_DIR%server.py"
