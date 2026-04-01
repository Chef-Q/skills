#!/usr/bin/env python3
"""
Markdown 顶部 front matter（YAML-like）解析与回写

约定：
- front matter 必须在文件起始处，以 `---` 开始，以 `---` 结束
- 只解析最常用的 `key: value` 形式（不引入 yaml 依赖）
- 回写时尽量保留原有行，仅更新/插入指定 key
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class FrontMatter:
    present: bool
    lines: Tuple[str, ...]
    values: Dict[str, str]
    body: str


def parse_front_matter(md_text: str) -> FrontMatter:
    if not md_text.startswith("---\n") and md_text.strip() != "---":
        return FrontMatter(present=False, lines=tuple(), values={}, body=md_text)

    lines = md_text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return FrontMatter(present=False, lines=tuple(), values={}, body=md_text)

    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        # 视作无 front matter，避免误伤
        return FrontMatter(present=False, lines=tuple(), values={}, body=md_text)

    fm_lines = [ln.rstrip("\n") for ln in lines[1:end]]
    body = "".join(lines[end + 1 :])
    values: Dict[str, str] = {}

    for ln in fm_lines:
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        if ":" not in s:
            continue
        k, v = s.split(":", 1)
        key = k.strip()
        val = v.strip()
        if val.startswith(("'", '"')) and val.endswith(("'", '"')) and len(val) >= 2:
            val = val[1:-1]
        if key:
            values[key] = val

    return FrontMatter(present=True, lines=tuple(fm_lines), values=values, body=body)


def upsert_front_matter_key(md_text: str, key: str, value: str, after_key: Optional[str] = None) -> str:
    fm = parse_front_matter(md_text)
    if not fm.present:
        # 没有 front matter：在最顶部创建
        out = ["---\n", f"{key}: {value}\n", "---\n"]
        if fm.body and not fm.body.startswith("\n"):
            out.append("\n")
        out.append(fm.body)
        return "".join(out)

    lines = list(fm.lines)
    replaced = False
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        if ":" not in s:
            continue
        k, _ = s.split(":", 1)
        if k.strip() == key:
            lines[i] = f"{key}: {value}"
            replaced = True
            break

    if not replaced:
        insert_at = len(lines)
        if after_key:
            for i, ln in enumerate(lines):
                s = ln.strip()
                if not s or s.startswith("#") or ":" not in s:
                    continue
                k, _ = s.split(":", 1)
                if k.strip() == after_key:
                    insert_at = i + 1
                    break
        lines.insert(insert_at, f"{key}: {value}")

    fm_text = "---\n" + "\n".join(lines).rstrip() + "\n---\n"
    body = fm.body
    if body and not body.startswith("\n"):
        fm_text += "\n"
    fm_text += body
    return fm_text

