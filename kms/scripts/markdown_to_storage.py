#!/usr/bin/env python3
"""
Markdown → Confluence storage（XHTML）转换器

设计目标：
- 覆盖常见 Markdown：标题、段落、粗体/斜体、链接、图片、列表、引用、代码块、表格
- 图片：解析本地路径并生成 ac:image + ri:attachment（配合上传附件）
- 图片大小：支持 width/height，输出为 ac:width / ac:height

图片大小语法（任选其一）：
- ![alt](./a.png){width=320}
- ![alt](./a.png){width=320 height=200}
- ![alt](./a.png =320x200)
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence, Tuple
from urllib.parse import quote


@dataclass(frozen=True)
class LocalImage:
    """本地图片引用（需要上传为附件）"""

    path: Path
    filename: str
    width: Optional[int] = None
    height: Optional[int] = None


@dataclass(frozen=True)
class ConvertResult:
    storage: str
    local_images: Tuple[LocalImage, ...]


_RE_FENCE = re.compile(r"^```(?P<lang>[a-zA-Z0-9_+-]*)\s*$")
_RE_HEADING = re.compile(r"^(?P<level>#{1,6})\s+(?P<title>.+?)\s*(?:\{#(?P<id>[A-Za-z0-9_-]+)\})?\s*$")
_RE_ANCHOR_ONLY = re.compile(r"^\s*\{#(?P<id>[A-Za-z0-9_-]+)\}\s*$")
_RE_HR = re.compile(r"^\s*([-*_]\s*){3,}\s*$")
_RE_OL = re.compile(r"^(?P<indent>\s*)(?P<num>\d+)\.\s+(?P<body>.+?)\s*$")
_RE_UL = re.compile(r"^(?P<indent>\s*)[-*+]\s+(?P<body>.+?)\s*$")

_RE_TABLE_ROW = re.compile(r"^\s*\|?.+\|.+\|?\s*$")
_RE_TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$")


def markdown_to_storage(md: str, images_root: Optional[Path] = None) -> ConvertResult:
    images_root = images_root or Path(".")
    images_root = images_root.expanduser().resolve()

    lines = md.replace("\r\n", "\n").split("\n")
    i = 0
    blocks: List[str] = []
    images: List[LocalImage] = []

    while i < len(lines):
        line = lines[i]

        if not line.strip():
            i += 1
            continue

        m_fence = _RE_FENCE.match(line)
        if m_fence:
            lang = (m_fence.group("lang") or "").strip()
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < len(lines) and lines[i].startswith("```"):
                i += 1
            blocks.append(_code_macro("\n".join(code_lines), lang))
            continue

        m_heading = _RE_HEADING.match(line)
        if m_heading:
            level = len(m_heading.group("level"))
            title = m_heading.group("title").strip()
            anchor_id = (m_heading.group("id") or "").strip()
            if anchor_id:
                blocks.append(_anchor_macro(anchor_id))
            blocks.append(f"<h{level}>{_inline(title, images_root, images)}</h{level}>")
            i += 1
            continue

        if _RE_HR.match(line):
            blocks.append("<hr/>")
            i += 1
            continue

        m_anchor = _RE_ANCHOR_ONLY.match(line)
        if m_anchor:
            blocks.append(_anchor_macro(m_anchor.group("id")))
            i += 1
            continue

        if line.lstrip().startswith(">"):
            quote_lines = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                q = lines[i].lstrip()[1:]
                if q.startswith(" "):
                    q = q[1:]
                quote_lines.append(q)
                i += 1
            content = "\n".join(quote_lines).strip()
            blocks.append(f"<blockquote><p>{_inline(content, images_root, images)}</p></blockquote>")
            continue

        # table
        if i + 1 < len(lines) and _RE_TABLE_ROW.match(line) and _RE_TABLE_SEP.match(lines[i + 1]):
            header = _split_table_row(line)
            i += 2
            body_rows: List[List[str]] = []
            while i < len(lines) and _RE_TABLE_ROW.match(lines[i]):
                body_rows.append(_split_table_row(lines[i]))
                i += 1
            blocks.append(_table_block(header, body_rows, images_root, images))
            continue

        # list
        if _RE_UL.match(line) or _RE_OL.match(line):
            html_list, next_i = _parse_list(lines, i, images_root, images)
            blocks.append(html_list)
            i = next_i
            continue

        # paragraph
        para_lines = []
        while i < len(lines) and lines[i].strip():
            if _RE_FENCE.match(lines[i]) or _RE_HEADING.match(lines[i]) or _RE_HR.match(lines[i]):
                break
            if lines[i].lstrip().startswith(">"):
                break
            if _RE_UL.match(lines[i]) or _RE_OL.match(lines[i]):
                break
            if i + 1 < len(lines) and _RE_TABLE_ROW.match(lines[i]) and _RE_TABLE_SEP.match(lines[i + 1]):
                break
            para_lines.append(lines[i])
            i += 1

        blocks.append(_paragraph_block(para_lines, images_root, images))

    storage = "".join(blocks).strip()
    if not storage:
        storage = "<p></p>"
    return ConvertResult(storage=storage, local_images=tuple(images))


def _code_macro(code: str, lang: str) -> str:
    lang = (lang or "").strip()
    lang_param = f'<ac:parameter ac:name="language">{html.escape(lang)}</ac:parameter>' if lang else ""
    # 使用 CDATA，避免代码中出现 HTML 被转义影响显示
    safe_code = code.replace("]]>", "]]]]><![CDATA[>")
    cdata = f"<![CDATA[{safe_code}]]>"
    return (
        '<ac:structured-macro ac:name="code" ac:schema-version="1">'
        f"{lang_param}"
        f"<ac:plain-text-body>{cdata}</ac:plain-text-body>"
        "</ac:structured-macro>"
    )


def _paragraph_block(lines: Sequence[str], images_root: Path, images: List[LocalImage]) -> str:
    # markdown：单段内的换行通常是软换行；这里做一个折中：
    # - 行尾两个空格 => <br/>
    # - 否则用空格连接
    parts: List[str] = []
    for raw in lines:
        if raw.endswith("  "):
            parts.append(raw.rstrip())
            parts.append("<br/>")
        else:
            parts.append(raw.strip())
            parts.append(" ")
    text = "".join(parts).strip()
    return f"<p>{_inline(text, images_root, images)}</p>"


def _split_table_row(row: str) -> List[str]:
    r = row.strip()
    if r.startswith("|"):
        r = r[1:]
    if r.endswith("|"):
        r = r[:-1]
    return [c.strip() for c in r.split("|")]


def _table_block(header: List[str], rows: List[List[str]], images_root: Path, images: List[LocalImage]) -> str:
    col_count = max([len(header)] + [len(r) for r in rows] + [1])
    header = header + [""] * (col_count - len(header))
    rows = [r + [""] * (col_count - len(r)) for r in rows]

    out = ["<table><thead><tr>"]
    for h in header:
        out.append(f"<th>{_inline(h, images_root, images)}</th>")
    out.append("</tr></thead><tbody>")
    for r in rows:
        out.append("<tr>")
        for c in r:
            out.append(f"<td>{_inline(c, images_root, images)}</td>")
        out.append("</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def _parse_list(
    lines: Sequence[str],
    start: int,
    images_root: Path,
    images: List[LocalImage],
) -> Tuple[str, int]:
    # 轻量级嵌套列表：以缩进层级为准（2 或 4 空格都可）
    def indent_len(s: str) -> int:
        return len(s) - len(s.lstrip(" "))

    kind = "ul" if _RE_UL.match(lines[start]) else "ol"
    base_indent = indent_len(lines[start])

    items: List[Tuple[str, List[str]]] = []
    i = start
    while i < len(lines):
        m_ul = _RE_UL.match(lines[i])
        m_ol = _RE_OL.match(lines[i])
        if not (m_ul or m_ol):
            break
        this_indent = indent_len(lines[i])
        if this_indent < base_indent:
            break
        if this_indent > base_indent:
            # 交给上一层作为 nested
            break
        body = (m_ul.group("body") if m_ul else m_ol.group("body")).strip()
        i += 1

        nested_lines: List[str] = []
        while i < len(lines) and lines[i].strip():
            nxt_indent = indent_len(lines[i])
            if nxt_indent <= base_indent and (_RE_UL.match(lines[i]) or _RE_OL.match(lines[i])):
                break
            if nxt_indent > base_indent:
                nested_lines.append(lines[i])
                i += 1
                continue
            # 同级但不是列表项：作为当前 item 的续行
            nested_lines.append(lines[i])
            i += 1

        items.append((body, nested_lines))

        # 跳过 item 后面的空行（但不吞掉后续块）
        while i < len(lines) and not lines[i].strip():
            i += 1
            break

    # task list：只有当本段列表全部是任务项且无嵌套时，才转换为 Confluence task-list
    task_candidates: List[Tuple[str, str]] = []
    all_task = True
    for body, nested in items:
        status, text = _parse_task_item(body)
        if status is None:
            all_task = False
            break
        if nested:
            all_task = False
            break
        task_candidates.append((status, text))

    if all_task and task_candidates:
        out = ["<ac:task-list>"]
        for status, text in task_candidates:
            out.append("<ac:task>")
            out.append(f"<ac:task-status>{status}</ac:task-status>")
            out.append(f"<ac:task-body><p>{_inline(text, images_root, images)}</p></ac:task-body>")
            out.append("</ac:task>")
        out.append("</ac:task-list>")
        return "".join(out), i

    out = [f"<{kind}>"]
    for body, nested in items:
        status, text = _parse_task_item(body)
        if status is not None:
            body = ("☑ " if status == "complete" else "☐ ") + text
        out.append("<li>")
        out.append(_inline(body, images_root, images))
        if nested:
            # nested 可能包含：续行段落 + 嵌套列表
            nested_md = "\n".join([ln[base_indent + 2 :] if ln.startswith(" " * (base_indent + 2)) else ln for ln in nested])
            nested_conv = markdown_to_storage(nested_md, images_root=images_root)
            images.extend(list(nested_conv.local_images))
            out.append(nested_conv.storage)
        out.append("</li>")
    out.append(f"</{kind}>")
    return "".join(out), i


def _inline(text: str, images_root: Path, images: List[LocalImage]) -> str:
    rendered, _ = _parse_inline(text, 0, images_root, images, stop=None)
    return rendered


def _anchor_macro(anchor_id: str) -> str:
    anchor_id = (anchor_id or "").strip()
    if not anchor_id:
        return ""
    # Confluence anchor 宏参数名为空字符串（从现网页面 storage 样本验证）
    return (
        '<ac:structured-macro ac:name="anchor" ac:schema-version="1">'
        f'<ac:parameter ac:name="">{html.escape(anchor_id)}</ac:parameter>'
        "</ac:structured-macro>"
    )


def _parse_task_item(body: str) -> Tuple[Optional[str], str]:
    """
    Returns:
        (status, text)
        - status: complete / incomplete / None(非任务项)
    """
    b = body.strip()
    if b.lower().startswith("[x] "):
        return "complete", b[4:]
    if b.startswith("[ ] "):
        return "incomplete", b[4:]
    return None, body


def _parse_inline(
    text: str,
    pos: int,
    images_root: Path,
    images: List[LocalImage],
    stop: Optional[str],
) -> Tuple[str, int]:
    out: List[str] = []
    buf: List[str] = []

    def flush() -> None:
        if not buf:
            return
        out.append(html.escape("".join(buf)))
        buf.clear()

    def emit(s: str) -> None:
        flush()
        out.append(s)

    i = pos
    while i < len(text):
        if stop and text.startswith(stop, i):
            break

        ch = text[i]

        if ch == "\\" and i + 1 < len(text):
            # markdown 转义：保留下一个字符的字面量
            buf.append(text[i + 1])
            i += 2
            continue

        if ch == "`":
            end = _find_unescaped(text, "`", i + 1)
            if end < 0:
                buf.append("`")
                i += 1
                continue
            code = text[i + 1 : end]
            emit(f"<code>{html.escape(code)}</code>")
            i = end + 1
            continue

        if text.startswith("![", i):
            parsed, next_i = _parse_image(text, i, images_root, images)
            if parsed is None:
                buf.append(ch)
                i += 1
                continue
            emit(parsed)
            i = next_i
            continue

        if ch == "[":
            parsed, next_i = _parse_link(text, i, images_root, images)
            if parsed is None:
                buf.append("[")
                i += 1
                continue
            emit(parsed)
            i = next_i
            continue

        matched = False
        for marker, wrap in (
            ("***", "strong_em"),
            ("___", "strong_em"),
            ("**", "strong"),
            ("__", "strong"),
            ("~~", "del"),
            ("++", "u"),
            ("*", "em"),
            ("_", "em"),
        ):
            if not text.startswith(marker, i):
                continue
            parsed, next_i = _parse_enclosed(text, i, marker, images_root, images, wrap)
            if parsed is None:
                buf.append(marker)
                i += len(marker)
            else:
                emit(parsed)
                i = next_i
            matched = True
            break

        if matched:
            continue

        buf.append(ch)
        i += 1

    flush()
    return "".join(out), i


def _find_unescaped(text: str, needle: str, start: int) -> int:
    i = start
    while i <= len(text) - len(needle):
        idx = text.find(needle, i)
        if idx < 0:
            return -1
        if idx > 0 and text[idx - 1] == "\\":
            i = idx + 1
            continue
        return idx
    return -1


def _parse_enclosed(
    text: str,
    pos: int,
    marker: str,
    images_root: Path,
    images: List[LocalImage],
    wrap: str,
) -> Tuple[Optional[str], int]:
    start = pos + len(marker)
    end = _find_unescaped(text, marker, start)
    if end < 0 or end == start:
        return None, pos
    inner = text[start:end]
    rendered, _ = _parse_inline(inner, 0, images_root, images, stop=None)

    if wrap == "strong_em":
        return f"<strong><em>{rendered}</em></strong>", end + len(marker)
    if wrap == "strong":
        return f"<strong>{rendered}</strong>", end + len(marker)
    if wrap == "em":
        return f"<em>{rendered}</em>", end + len(marker)
    if wrap == "del":
        return f"<del>{rendered}</del>", end + len(marker)
    if wrap == "u":
        return f"<u>{rendered}</u>", end + len(marker)
    return None, pos


def _parse_link(
    text: str,
    pos: int,
    images_root: Path,
    images: List[LocalImage],
) -> Tuple[Optional[str], int]:
    end_label = _find_unescaped(text, "]", pos + 1)
    if end_label < 0:
        return None, pos
    if end_label + 1 >= len(text) or text[end_label + 1] != "(":
        return None, pos
    end_url = _find_matching_paren(text, end_label + 1)
    if end_url < 0:
        return None, pos

    label_raw = text[pos + 1 : end_label]
    label_html, _ = _parse_inline(label_raw, 0, images_root, images, stop=None)
    url_raw = text[end_label + 2 : end_url].strip()
    if not url_raw:
        return None, pos
    href = html.escape(url_raw, quote=True)
    return f'<a href="{href}">{label_html}</a>', end_url + 1


def _parse_image(
    text: str,
    pos: int,
    images_root: Path,
    images: List[LocalImage],
) -> Tuple[Optional[str], int]:
    # ![alt](src){meta}
    if not text.startswith("![", pos):
        return None, pos
    end_alt = _find_unescaped(text, "]", pos + 2)
    if end_alt < 0:
        return None, pos
    if end_alt + 1 >= len(text) or text[end_alt + 1] != "(":
        return None, pos
    end_paren = _find_matching_paren(text, end_alt + 1)
    if end_paren < 0:
        return None, pos

    alt = text[pos + 2 : end_alt]
    inner = text[end_alt + 2 : end_paren].strip()

    width: Optional[int] = None
    height: Optional[int] = None
    src = inner

    m_size = re.match(r"^(?P<src>.+?)\s*=\s*(?P<w>\d+)\s*x\s*(?P<h>\d+)\s*$", inner)
    if m_size:
        src = (m_size.group("src") or "").strip()
        width = int(m_size.group("w"))
        height = int(m_size.group("h"))

    next_i = end_paren + 1
    if next_i < len(text) and text[next_i] == "{":
        end_meta = _find_unescaped(text, "}", next_i + 1)
        if end_meta > 0:
            meta = text[next_i : end_meta + 1]
            w2, h2 = _parse_size(meta, "")
            width = w2 if w2 is not None else width
            height = h2 if h2 is not None else height
            next_i = end_meta + 1

    return _image_to_storage(alt, src, width, height, images_root, images), next_i


def _find_matching_paren(text: str, open_pos: int) -> int:
    if open_pos < 0 or open_pos >= len(text) or text[open_pos] != "(":
        return -1
    depth = 0
    i = open_pos
    while i < len(text):
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _parse_size(meta: str, size: str) -> Tuple[Optional[int], Optional[int]]:
    width: Optional[int] = None
    height: Optional[int] = None

    if size:
        try:
            width = int(size)
        except Exception:
            width = None

    if meta:
        # {width=320 height=200} / {w=320 h=200}
        m_w = re.search("(?:^|[\\s,{])(?:width|w)\\s*=\\s*(\\d+)", meta)
        m_h = re.search("(?:^|[\\s,{])(?:height|h)\\s*=\\s*(\\d+)", meta)
        if m_w:
            width = int(m_w.group(1))
        if m_h:
            height = int(m_h.group(1))

    return width, height


def _image_to_storage(
    alt: str,
    src: str,
    width: Optional[int],
    height: Optional[int],
    images_root: Path,
    images: List[LocalImage],
) -> str:
    attrs = []
    if width:
        attrs.append(f'ac:width="{int(width)}"')
    if height:
        attrs.append(f'ac:height="{int(height)}"')
    attr_text = (" " + " ".join(attrs)) if attrs else ""

    # remote image
    if src.startswith("http://") or src.startswith("https://"):
        url = html.escape(src, quote=True)
        return f'<ac:image{attr_text}><ri:url ri:value="{url}"/></ac:image>'

    # local image
    p = Path(src)
    if not p.is_absolute():
        p = (images_root / p).resolve()
    if not p.exists() or not p.is_file():
        raise FileNotFoundError(f"图片文件不存在: {p}")

    filename = p.name
    images.append(LocalImage(path=p, filename=filename, width=width, height=height))
    filename_q = html.escape(filename, quote=True)
    # alt 在 Confluence storage 中通常不是必须；这里用 ac:caption/alt 会更复杂，先忽略
    return f'<ac:image{attr_text}><ri:attachment ri:filename="{filename_q}"/></ac:image>'
