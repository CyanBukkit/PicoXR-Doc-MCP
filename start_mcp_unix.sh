#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "===================================="
echo " Pico XR 文档 MCP 一键启动"
echo "===================================="
echo

if ! command -v conda >/dev/null 2>&1; then
  echo "[错误] 未找到 conda。"
  echo "请先安装 Miniconda 或 Anaconda，然后重新打开终端运行本脚本。"
  exit 1
fi

if ! conda env list | awk '{print $1}' | grep -qx "mcpmaker"; then
  echo "[INFO] 创建 conda 环境 mcpmaker..."
  conda create -y -n mcpmaker python=3.11
fi

echo "[INFO] 安装/检查依赖..."
conda run -n mcpmaker python -m pip install -r requirements.txt
conda run -n mcpmaker python -m playwright install chromium

if [ ! -f "data/pico_docs_full.json" ]; then
  echo "[INFO] 未找到文档数据，开始爬取 Pico 文档..."
  echo "[INFO] 首次运行可能需要较长时间。"
  export CRAWL4_AI_BASE_DIRECTORY="$PWD"
  conda run -n mcpmaker python crawl_docs_v3.py
fi

echo
echo "[OK] MCP 服务器即将启动（stdio 模式）。"
echo "[提示] 用于 Claude Desktop / WorkBuddy 时，请将 mcp_config.json 中 command 改为 conda，args 使用："
echo "       run -n mcpmaker python $PWD/server.py"
echo

conda run -n mcpmaker python server.py
