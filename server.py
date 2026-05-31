"""
Pico XR 开发文档 MCP 知识库服务器
基于 FastMCP 构建，提供 Pico XR 开发文档的智能搜索与查询功能

使用方法:
  python server.py              # 启动 stdio 模式（用于 Claude Desktop / WorkBuddy）
  python server.py --port 8000  # 启动 Streamable HTTP 模式（用于远程调用）
"""

import json
import re
import sys
import io
from pathlib import Path
from typing import Optional

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from mcp.server.fastmcp import FastMCP


def app_base_dir() -> Path:
    """Return source dir in development, or PyInstaller temp dir in bundled exe."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).parent


# 数据目录
DATA_DIR = app_base_dir() / "data"
FULL_DATA_FILE = DATA_DIR / "pico_docs_full.json"
INDEX_FILE = DATA_DIR / "pico_docs_index.json"

# 初始化 FastMCP 服务器
mcp = FastMCP(
    name="Pico XR 开发文档知识库",
    instructions="""
这是 PICO XR 官方开发文档的知识库 MCP 服务器。

可用工具：
- search_docs: 全文搜索文档（支持关键词搜索）
- get_doc: 获取指定文档的完整内容
- list_categories: 列出所有文档分类
- list_docs_by_category: 按分类列出文档
- get_doc_by_url: 通过 URL 获取文档内容
- get_stats: 获取知识库统计信息

文档覆盖：Unity SDK、Unreal SDK、Native SDK、OpenXR、设备介绍、设计指南、分发上架等。
""",
)

# 全局缓存
_docs_cache: list[dict] | None = None
_index_cache: list[dict] | None = None


def load_docs() -> list[dict]:
    """加载完整文档数据（带缓存）"""
    global _docs_cache
    if _docs_cache is None:
        if not FULL_DATA_FILE.exists():
            raise FileNotFoundError(
                f"文档数据文件不存在: {FULL_DATA_FILE}\n"
                "请先运行 crawl_docs.py 爬取文档数据！"
            )
        with open(FULL_DATA_FILE, encoding="utf-8") as f:
            _docs_cache = json.load(f)
    return _docs_cache


def load_index() -> list[dict]:
    """加载文档索引（带缓存）"""
    global _index_cache
    if _index_cache is None:
        if not INDEX_FILE.exists():
            raise FileNotFoundError(
                f"文档索引文件不存在: {INDEX_FILE}\n"
                "请先运行 crawl_docs.py 爬取文档数据！"
            )
        with open(INDEX_FILE, encoding="utf-8") as f:
            _index_cache = json.load(f)
    return _index_cache


def search_text(text: str, query: str) -> float:
    """计算文本与查询词的相关性分数（0~1）"""
    if not text or not query:
        return 0.0
    text_lower = text.lower()
    query_lower = query.lower()

    # 分词查询（支持中英文空格分隔）
    terms = re.split(r"[\s,，]+", query_lower.strip())
    terms = [t for t in terms if t]

    # 对中文查询，如果只有一个连续词且长度>=2，额外拆分成双字组合
    cjk_bigrams = []
    for term in terms:
        if len(term) >= 3 and re.match(r"^[\u4e00-\u9fff]+$", term):
            for i in range(len(term) - 1):
                cjk_bigrams.append(term[i:i+2])
    terms.extend(cjk_bigrams)
    terms = list(set(terms))  # 去重

    if not terms:
        return 0.0

    score = 0.0
    for term in terms:
        if term in text_lower:
            # 标题命中权重更高
            score += 1.0
            # 多次出现加分
            count = text_lower.count(term)
            score += min(count * 0.1, 0.5)

    # 精确短语命中加分
    if query_lower in text_lower:
        score += 2.0

    # 归一化
    return min(score / (len(terms) * 2), 1.0)


# ============================================================
# MCP 工具定义
# ============================================================


@mcp.tool()
def search_docs(
    query: str,
    category: Optional[str] = None,
    max_results: int = 10,
    include_content: bool = False,
) -> str:
    """
    搜索 Pico XR 开发文档。

    Args:
        query: 搜索关键词，支持中英文，例如 "手柄输入"、"controller input"、"渲染优化"
        category: 可选的分类过滤，例如 "Unity SDK"、"Unreal SDK"、"OpenXR"、"设计指南"
        max_results: 返回结果数量（默认 10，最大 30）
        include_content: 是否包含完整文档内容（默认只返回摘要）

    Returns:
        搜索结果列表，包含文档标题、URL、分类和摘要
    """
    try:
        if include_content:
            docs = load_docs()
        else:
            docs = load_index()
    except FileNotFoundError as e:
        return f"❌ 错误：{e}"

    if not query.strip():
        return "❌ 请提供搜索关键词"

    max_results = min(max_results, 30)
    results = []

    for doc in docs:
        # 分类过滤
        if category and doc.get("category") != category:
            continue

        # 计算相关性分数
        title_score = search_text(doc.get("title", ""), query) * 3.0
        content_key = "markdown" if include_content else "summary"
        content_score = search_text(doc.get(content_key, ""), query)
        total_score = title_score + content_score

        if total_score > 0:
            results.append((total_score, doc))

    # 按相关性排序
    results.sort(key=lambda x: x[0], reverse=True)
    results = results[:max_results]

    if not results:
        return f"😕 没有找到与 '{query}' 相关的文档" + (f"（分类：{category}）" if category else "")

    # 格式化输出
    output_lines = [f"🔍 搜索 '{query}' 的结果（共 {len(results)} 条）：\n"]

    for i, (score, doc) in enumerate(results, 1):
        title = doc.get("title", "无标题")
        url = doc.get("url", "")
        cat = doc.get("category", "未知")

        output_lines.append(f"## {i}. {title}")
        output_lines.append(f"- **分类**: {cat}")
        output_lines.append(f"- **链接**: {url}")
        output_lines.append(f"- **相关度**: {score:.2f}")

        if include_content:
            content = doc.get("markdown", "")[:1000]
            output_lines.append(f"\n{content}...")
        else:
            summary = doc.get("summary", "")[:200]
            output_lines.append(f"- **摘要**: {summary}")

        output_lines.append("")

    return "\n".join(output_lines)


@mcp.tool()
def get_doc(doc_id: str) -> str:
    """
    通过文档 ID 获取完整文档内容。

    Args:
        doc_id: 文档的唯一标识符（可通过 search_docs 的结果获取，或从 list_docs_by_category 中获取）

    Returns:
        文档的完整 Markdown 内容
    """
    try:
        docs = load_docs()
    except FileNotFoundError as e:
        return f"❌ 错误：{e}"

    for doc in docs:
        if doc.get("id") == doc_id:
            title = doc.get("title", "无标题")
            url = doc.get("url", "")
            category = doc.get("category", "未知")
            markdown = doc.get("markdown", "内容为空")
            crawled_at = doc.get("crawled_at", "未知")

            return f"""# {title}

**分类**: {category}
**来源**: {url}
**采集时间**: {crawled_at}

---

{markdown}
"""

    return f"❌ 未找到 ID 为 '{doc_id}' 的文档。请使用 search_docs 或 list_docs_by_category 获取有效的文档 ID。"


@mcp.tool()
def get_doc_by_url(url: str) -> str:
    """
    通过文档 URL 获取完整文档内容。

    Args:
        url: Pico 文档的完整 URL，例如 "https://developer-cn.picoxr.com/document/unity/input-mapping/"

    Returns:
        文档的完整 Markdown 内容
    """
    try:
        docs = load_docs()
    except FileNotFoundError as e:
        return f"❌ 错误：{e}"

    # 规范化 URL（去掉末尾斜杠和 hash）
    normalized_url = url.split("#")[0].rstrip("/")

    for doc in docs:
        doc_url = doc.get("url", "").rstrip("/")
        if doc_url == normalized_url or doc_url == url:
            title = doc.get("title", "无标题")
            category = doc.get("category", "未知")
            markdown = doc.get("markdown", "内容为空")
            crawled_at = doc.get("crawled_at", "未知")

            return f"""# {title}

**分类**: {category}
**来源**: {doc.get("url", url)}
**采集时间**: {crawled_at}

---

{markdown}
"""

    return f"❌ 未找到 URL '{url}' 对应的文档。该 URL 可能不在知识库中，或 URL 格式有误。"


@mcp.tool()
def list_categories() -> str:
    """
    列出知识库中所有文档分类及各分类的文档数量。

    Returns:
        分类列表及统计信息
    """
    try:
        index = load_index()
    except FileNotFoundError as e:
        return f"❌ 错误：{e}"

    from collections import Counter

    category_count = Counter(doc.get("category", "未知") for doc in index)

    output_lines = [f"📚 Pico XR 开发文档知识库 - 分类总览\n"]
    output_lines.append(f"**总文档数**: {len(index)} 篇\n")

    for category, count in sorted(category_count.items(), key=lambda x: -x[1]):
        output_lines.append(f"- **{category}**: {count} 篇")

    output_lines.append("\n💡 使用 `list_docs_by_category(category='分类名')` 查看具体文档列表")
    output_lines.append("💡 使用 `search_docs(query='关键词', category='分类名')` 在分类内搜索")

    return "\n".join(output_lines)


@mcp.tool()
def list_docs_by_category(category: str, page: int = 1, page_size: int = 20) -> str:
    """
    按分类列出文档，支持分页。

    Args:
        category: 文档分类名，例如 "Unity SDK"、"Unreal SDK"、"OpenXR"、"设备介绍"、"设计指南"、"分发上架"
        page: 页码（从 1 开始，默认第 1 页）
        page_size: 每页文档数（默认 20，最大 50）

    Returns:
        该分类下的文档列表（含标题、URL 和简短摘要）
    """
    try:
        index = load_index()
    except FileNotFoundError as e:
        return f"❌ 错误：{e}"

    # 过滤分类
    filtered = [doc for doc in index if doc.get("category") == category]

    if not filtered:
        # 尝试模糊匹配
        all_categories = list(set(doc.get("category", "") for doc in index))
        matched = [c for c in all_categories if category.lower() in c.lower() or c.lower() in category.lower()]
        if matched:
            return f"❌ 未找到分类 '{category}'，你是否想找：{', '.join(matched)}？"
        return f"❌ 未找到分类 '{category}'。使用 list_categories() 查看所有可用分类。"

    page_size = min(page_size, 50)
    total = len(filtered)
    total_pages = (total + page_size - 1) // page_size
    page = max(1, min(page, total_pages))

    start = (page - 1) * page_size
    end = start + page_size
    page_docs = filtered[start:end]

    output_lines = [
        f"📂 **{category}** - 文档列表",
        f"共 {total} 篇 | 第 {page}/{total_pages} 页\n",
    ]

    for i, doc in enumerate(page_docs, start + 1):
        title = doc.get("title", "无标题")
        url = doc.get("url", "")
        doc_id = doc.get("id", "")
        summary = doc.get("summary", "")[:100]

        output_lines.append(f"**{i}. {title}**")
        output_lines.append(f"   ID: `{doc_id}`")
        output_lines.append(f"   URL: {url}")
        if summary:
            output_lines.append(f"   {summary}...")
        output_lines.append("")

    if total_pages > 1:
        output_lines.append(f"\n📌 使用 `list_docs_by_category(category='{category}', page={page + 1})` 查看下一页")

    return "\n".join(output_lines)


@mcp.tool()
def get_stats() -> str:
    """
    获取知识库的统计信息，包括文档总数、分类分布、最近更新时间等。

    Returns:
        知识库统计信息
    """
    try:
        index = load_index()
        docs = load_docs()
    except FileNotFoundError as e:
        return f"❌ 错误：{e}\n请先运行 crawl_docs.py 爬取文档！"

    from collections import Counter

    category_count = Counter(doc.get("category", "未知") for doc in index)

    # 计算总字符数
    total_chars = sum(len(doc.get("markdown", "")) for doc in docs)

    # 最新爬取时间
    crawled_times = [doc.get("crawled_at", "") for doc in docs if doc.get("crawled_at")]
    latest_crawl = max(crawled_times) if crawled_times else "未知"

    output_lines = [
        "📊 **Pico XR 开发文档知识库 - 统计信息**\n",
        f"| 指标 | 数值 |",
        f"|------|------|",
        f"| 文档总数 | {len(index)} 篇 |",
        f"| 总内容量 | {total_chars:,} 字符 |",
        f"| 分类数 | {len(category_count)} 个 |",
        f"| 最新采集时间 | {latest_crawl} |",
        f"",
        f"**分类分布：**",
    ]

    for category, count in sorted(category_count.items(), key=lambda x: -x[1]):
        output_lines.append(f"- {category}: {count} 篇")

    output_lines.extend([
        "",
        "**使用提示：**",
        "- `search_docs(query='关键词')` - 全文搜索",
        "- `list_categories()` - 查看所有分类",
        "- `list_docs_by_category(category='Unity SDK')` - 按分类浏览",
        "- `get_doc(doc_id='...')` - 获取完整文档",
        "- `get_doc_by_url(url='...')` - 通过 URL 获取文档",
    ])

    return "\n".join(output_lines)


# ============================================================
# 入口
# ============================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Pico XR 开发文档 MCP 知识库服务器")
    parser.add_argument("--port", type=int, default=None, help="Streamable HTTP 模式端口（不指定则使用 stdio）")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Streamable HTTP 模式绑定地址")
    args = parser.parse_args()

    if args.port:
        mcp.settings.host = args.host
        mcp.settings.port = args.port
        print(f"Starting Streamable HTTP mode: http://{args.host}:{args.port}/mcp")
        mcp.run(transport="streamable-http")
    else:
        print("Starting stdio mode", file=sys.stderr)
        mcp.run(transport="stdio")
