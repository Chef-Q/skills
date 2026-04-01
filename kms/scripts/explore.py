#!/usr/bin/env python3
"""
探索 KMS（Confluence）系统信息并生成 Markdown 报告

用途：
- 快速了解可见空间、默认空间 DR 的页面结构与常见宏
- 为 storage→Markdown 的解析覆盖提供样本
"""

from __future__ import annotations

import argparse
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from common import default_space, load_auth
from kms_api import KmsClient


@dataclass(frozen=True)
class PageSample:
    page_id: str
    title: str
    webui: str
    space_key: str
    macros: Tuple[str, ...]
    flags: Tuple[str, ...]


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="探索 KMS 并生成系统信息 Markdown")
    p.add_argument("--space", default=None, help="空间 key（默认 DR）")
    p.add_argument("--limit-spaces", type=int, default=80)
    p.add_argument("--sample-pages", type=int, default=15, help="样本页数量（通过 search + expand 一次获取 storage）")
    p.add_argument("--out", default=str(Path("docs") / "kms-system-info.md"))
    return p.parse_args()


def _macro_names(storage: str) -> List[str]:
    return re.findall(r'<ac:structured-macro[^>]*ac:name="([^"]+)"', storage)


def _flags(storage: str) -> List[str]:
    flags = []
    if "<table" in storage:
        flags.append("table")
    if "<ac:image" in storage:
        flags.append("image")
    if "<ri:attachment" in storage:
        flags.append("attachment")
    if "<ac:link" in storage:
        flags.append("ac:link")
    if re.search(r"https?://work\\.fineres\\.com/browse/[A-Z]+-\\d+", storage):
        flags.append("jira-url")
    if 'ac:name="jira"' in storage:
        flags.append("jira-macro")
    return flags


def _webui_url(server: str, webui_path: Optional[str], page_id: str) -> str:
    if webui_path:
        return f"{server}{webui_path}"
    return f"{server}/pages/viewpage.action?pageId={page_id}"

def _add_sample_from_search(
    client: KmsClient,
    server: str,
    cql: str,
    mark_flag: str,
    macro_counter: Counter[str],
    samples: List[PageSample],
) -> None:
    result = client.search_content(cql, limit=1, start=0, expand="body.storage,space")
    if not result.get("results"):
        return
    r = result["results"][0]
    page_id = str(r.get("id"))
    title = str(r.get("title") or "")
    webui = _webui_url(server, (r.get("_links") or {}).get("webui"), page_id)
    space_key = str((r.get("space") or {}).get("key") or "")
    storage = ((r.get("body") or {}).get("storage") or {}).get("value") or ""
    macros = sorted(set(_macro_names(storage)))
    flags = sorted(set(_flags(storage) + [mark_flag]))
    for m in macros:
        macro_counter[m] += 1
    samples.append(
        PageSample(
            page_id=page_id,
            title=title,
            webui=webui,
            space_key=space_key,
            macros=tuple(macros),
            flags=tuple(flags),
        )
    )


def main() -> int:
    args = _parse_args()
    auth = load_auth()
    client = KmsClient(auth)

    space_key = args.space or default_space()
    user = client.get_current_user()
    space = client.get_space(space_key)

    spaces = client.list_spaces(limit=args.limit_spaces)

    macro_counter: Counter[str] = Counter()
    samples: List[PageSample] = []

    # 样本采集：用 content search + expand 一次拿到 storage，减少请求数，降低限流概率
    sample_size = max(0, int(args.sample_pages))
    if sample_size > 0:
        cql = f'space="{space_key}" and type=page order by created desc'
        result = client.search_content(cql, limit=sample_size, start=0, expand="body.storage,space")
        for r in result.get("results", []):
            page_id = str(r.get("id"))
            title = str(r.get("title") or "")
            webui = _webui_url(auth.server, (r.get("_links") or {}).get("webui"), page_id)
            space_key_ = str((r.get("space") or {}).get("key") or "")
            storage = ((r.get("body") or {}).get("storage") or {}).get("value") or ""
            macros = sorted(set(_macro_names(storage)))
            flags = sorted(set(_flags(storage)))
            for m in macros:
                macro_counter[m] += 1
            samples.append(
                PageSample(
                    page_id=page_id,
                    title=title,
                    webui=webui,
                    space_key=space_key_,
                    macros=tuple(macros),
                    flags=tuple(flags),
                )
            )

    # 跨空间样本：覆盖 jira 宏 / jira 超链接 / expand 等典型格式（每类 1 条，额外请求很少）
    _add_sample_from_search(
        client,
        auth.server,
        cql='macro = "jira" and type=page',
        mark_flag="sample:jira-macro",
        macro_counter=macro_counter,
        samples=samples,
    )
    _add_sample_from_search(
        client,
        auth.server,
        cql='type=page and text ~ "work.fineres.com/browse"',
        mark_flag="sample:jira-url",
        macro_counter=macro_counter,
        samples=samples,
    )
    _add_sample_from_search(
        client,
        auth.server,
        cql=f'space="{space_key}" and type=page and macro = "expand"',
        mark_flag="sample:expand",
        macro_counter=macro_counter,
        samples=samples,
    )

    macro_to_pages: Dict[str, List[Tuple[str, str]]] = defaultdict(list)
    for s in samples:
        for m in s.macros:
            macro_to_pages[m].append((s.page_id, s.title))

    out_path = Path(args.out).expanduser()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines: List[str] = []
    lines.append(f"# KMS（Confluence）系统信息（自动探索）\n")
    lines.append(f"- 生成时间: {now}\n")
    lines.append(f"- server: {auth.server}\n")
    lines.append(f"- 登录: Basic Auth（KMS_USERNAME / KMS_PASSWORD）\n")
    lines.append(f"- 默认空间: {space_key}（{space.get('name')}）\n")
    lines.append(f"- 当前用户: {user.get('displayName')} ({user.get('username')})\n")
    lines.append("\n")

    lines.append("## 常用 URL 规则\n")
    lines.append(f"- 页面 webui: `{auth.server}/pages/viewpage.action?pageId=<pageId>`\n")
    lines.append(f"- 页面 REST: `{auth.server}/rest/api/content/<pageId>`\n")
    lines.append(f"- 附件下载（常见）: `{auth.server}/download/attachments/<pageId>/<filename>`\n")
    lines.append("\n")

    lines.append("## 可见空间（截断）\n")
    for s in spaces[: min(len(spaces), 40)]:
        key = s.get("key")
        name = s.get("name")
        webui = (s.get("_links") or {}).get("webui")
        url = f"{auth.server}{webui}" if webui else ""
        lines.append(f"- `{key}`: {name} {url}\n")
    if len(spaces) > 40:
        lines.append(f"- ...（省略 {len(spaces) - 40} 个）\n")
    lines.append("\n")

    lines.append(f"## 空间 `{space_key}` 页面样本（前 {len(samples)} 条）\n")
    for s in samples[: min(len(samples), 20)]:
        macro_text = ", ".join(s.macros) if s.macros else "-"
        flag_text = ", ".join(s.flags) if s.flags else "-"
        lines.append(f"- `{s.page_id}` {s.title}\n")
        lines.append(f"  - space: {s.space_key}\n")
        lines.append(f"  - webui: {s.webui}\n")
        lines.append(f"  - macros: {macro_text}\n")
        lines.append(f"  - flags: {flag_text}\n")
    if len(samples) > 20:
        lines.append(f"- ...（省略 {len(samples) - 20} 条）\n")
    lines.append("\n")

    lines.append("## 常见宏统计（来自样本 storage）\n")
    if not macro_counter:
        lines.append("- （样本中未发现 structured-macro）\n")
    else:
        for name, cnt in macro_counter.most_common(30):
            lines.append(f"- `{name}`: {cnt}\n")
    lines.append("\n")

    lines.append("## 宏样本页索引（前 5 条）\n")
    if not macro_to_pages:
        lines.append("- （无）\n")
    else:
        for name in sorted(macro_to_pages.keys()):
            pages_ = macro_to_pages[name][:5]
            text = "; ".join([f"{pid} {title}" for pid, title in pages_])
            lines.append(f"- `{name}`: {text}\n")
    lines.append("\n")

    lines.append("## 解析覆盖说明（storage→Markdown）\n")
    lines.append("- 支持：标题/段落/列表/表格/链接/图片/附件/代码块\n")
    lines.append("- 宏：`code` 转 fenced code；`view-file` 转附件链接；`expand` 转 `<details>`；`toc/children/...` 输出占位提示\n")
    lines.append("- Jira：检测 `work.fineres.com/browse/KEY-123` 链接并保留为 Markdown 链接\n")
    lines.append("\n")

    out_path.write_text("".join(lines), encoding="utf-8")
    print(f"✓ written: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
