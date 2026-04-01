#!/usr/bin/env python3
"""
Confluence storage（XHTML） → Markdown（可读文本）转换器

重点覆盖：
- 标题、段落、列表、表格、代码块
- Confluence 常见宏：code / toc / children / expand / view-file / livesearch / contributors
- Confluence 链接：ac:link + ri:page/ri:url/ri:attachment
- 图片/附件：ac:image / ri:attachment
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple
from urllib.parse import quote, quote_plus

from lxml import etree


AC_NS = "http://atlassian.com/content"
RI_NS = "http://atlassian.com/resource/identifier"


@dataclass(frozen=True)
class RenderContext:
    server: str
    page_id: Optional[str] = None
    space_key: Optional[str] = None


def _wrap_storage(storage: str) -> bytes:
    return (
        f'<root xmlns:ac="{AC_NS}" xmlns:ri="{RI_NS}">{storage}</root>'.encode("utf-8", errors="ignore")
    )


def _parse_storage(storage: str) -> etree._Element:
    parser = etree.XMLParser(recover=True, resolve_entities=False, no_network=True)
    return etree.fromstring(_wrap_storage(storage), parser=parser)


def _ns_attr(el: etree._Element, ns: str, name: str) -> Optional[str]:
    return el.get(f"{{{ns}}}{name}")


def _local_tag(el: etree._Element) -> Tuple[Optional[str], str]:
    if not isinstance(el.tag, str):
        return None, ""
    if el.tag.startswith("{"):
        ns, local = el.tag[1:].split("}", 1)
        return ns, local
    return None, el.tag


def _text(s: Optional[str]) -> str:
    if not s:
        return ""
    s = s.replace("\u00a0", " ")
    s = s.replace("&nbsp;", " ")
    return s


def _collapse_ws(s: str) -> str:
    s = re.sub(r"[ \t]+\n", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip() + "\n"


def storage_to_markdown(storage: str, ctx: RenderContext) -> str:
    root = _parse_storage(storage)
    md = _render_children(root, ctx, indent=0, list_kind=None, list_index=1)
    return _collapse_ws(md)


def _render_children(
    el: etree._Element,
    ctx: RenderContext,
    indent: int,
    list_kind: Optional[str],
    list_index: int,
) -> str:
    parts: List[str] = []
    if el.text:
        parts.append(_text(el.text))
    for child in el:
        rendered = _render_node(child, ctx, indent=indent, list_kind=list_kind, list_index=list_index)
        if rendered:
            if parts and parts[-1] and not parts[-1].endswith((" ", "\n")) and rendered.startswith("["):
                # 常见场景：两个链接/宏紧挨（例如表格里连续多个 Jira 链接），补一个空格更可读
                if parts[-1].endswith((")", "]")):
                    parts.append(" ")
            parts.append(rendered)
        if child.tail:
            parts.append(_text(child.tail))
    return "".join(parts)


def _render_node(
    el: etree._Element,
    ctx: RenderContext,
    indent: int,
    list_kind: Optional[str],
    list_index: int,
) -> str:
    ns, tag = _local_tag(el)
    if ns == AC_NS:
        if tag == "structured-macro":
            return _render_macro(el, ctx, indent=indent)
        if tag == "link":
            return _render_ac_link(el, ctx)
        if tag == "image":
            return _render_ac_image(el, ctx)
        if tag in {"layout", "layout-section", "layout-cell"}:
            return _render_children(el, ctx, indent=indent, list_kind=list_kind, list_index=list_index)

    if tag in {"p"}:
        content = _render_children(el, ctx, indent=indent, list_kind=None, list_index=1).strip()
        if not content:
            return "\n"
        return f"{content}\n\n"

    if tag in {"br"}:
        return "\n"

    if tag in {"blockquote"}:
        inner = _render_children(el, ctx, indent=indent, list_kind=None, list_index=1).strip()
        if not inner:
            return ""
        return _as_blockquote(inner) + "\n\n"

    if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
        level = int(tag[1])
        title = _render_children(el, ctx, indent=indent, list_kind=None, list_index=1).strip()
        if not title:
            return ""
        return f"{'#' * level} {title}\n\n"

    if tag in {"strong", "b"}:
        inner = _render_children(el, ctx, indent=indent, list_kind=list_kind, list_index=list_index)
        if not inner:
            return ""
        return f"**{inner}**"

    if tag in {"em", "i"}:
        inner = _render_children(el, ctx, indent=indent, list_kind=list_kind, list_index=list_index)
        if not inner:
            return ""
        return f"*{inner}*"

    if tag in {"code"}:
        # code 内可能嵌套 strong/link 等，直接取纯文本更稳
        content = "".join(el.itertext())
        content = content.replace("`", "\\`")
        return f"`{content}`"

    if tag in {"pre"}:
        code = "".join(el.itertext())
        code = code.rstrip("\n")
        return f"```\n{code}\n```\n\n"

    if tag in {"a"}:
        href = el.get("href") or ""
        label = "".join(el.itertext()).strip() or href
        if href:
            return f"[{label}]({href})"
        return label

    if tag in {"ul", "ol"}:
        kind = "ul" if tag == "ul" else "ol"
        return _render_list(el, ctx, indent=indent, kind=kind)

    if tag == "li":
        return _render_list_item(el, ctx, indent=indent, kind=list_kind or "ul", index=list_index)

    if tag == "table":
        return _render_table(el, ctx)

    if tag in {"thead", "tbody", "tr", "td", "th"}:
        return _render_children(el, ctx, indent=indent, list_kind=list_kind, list_index=list_index)

    if tag in {"div", "span", "section"}:
        return _render_children(el, ctx, indent=indent, list_kind=list_kind, list_index=list_index)

    if tag in {"iframe", "embed", "object"}:
        return _render_embedded_html(el)

    # 兜底：尽量保留文字
    return _render_children(el, ctx, indent=indent, list_kind=list_kind, list_index=list_index)


def _render_list(el: etree._Element, ctx: RenderContext, indent: int, kind: str) -> str:
    lines: List[str] = []
    index = 1
    for child in el:
        ns, tag = _local_tag(child)
        if tag != "li":
            continue
        lines.append(_render_list_item(child, ctx, indent=indent, kind=kind, index=index))
        index += 1
    return "".join(lines) + ("\n" if lines else "")


def _render_list_item(el: etree._Element, ctx: RenderContext, indent: int, kind: str, index: int) -> str:
    prefix = "- " if kind == "ul" else f"{index}. "
    pad = " " * indent
    content, nested_blocks = _render_li_parts(el, ctx, indent=indent)
    if not content and not nested_blocks:
        return f"{pad}{prefix}\n"

    rendered = _indent_bullet(content, pad + prefix, follow_indent=len(pad) + len(prefix))
    out = rendered + "\n"

    for nb in nested_blocks:
        if not nb.strip():
            continue
        out += _indent_lines(nb.rstrip(), " " * (indent + 2)) + "\n"
    return out


def _render_table(el: etree._Element, ctx: RenderContext) -> str:
    grid = _table_to_grid(el, ctx)
    if not grid:
        return ""
    col_count = max(len(r) for r in grid)
    norm = [r + [""] * (col_count - len(r)) for r in grid]
    header = norm[0]
    sep = ["---"] * col_count
    body = norm[1:] if len(norm) > 1 else []

    def fmt(r: Sequence[str]) -> str:
        return "| " + " | ".join(_escape_table_cell(c) for c in r) + " |\n"

    out = [fmt(header), fmt(sep)]
    out.extend(fmt(r) for r in body)
    out.append("\n")
    return "".join(out)


def _render_macro(el: etree._Element, ctx: RenderContext, indent: int) -> str:
    name = _ns_attr(el, AC_NS, "name") or ""
    name = name.strip()

    if name == "jira":
        key = ""
        jql = ""
        for p in el.findall(f"{{{AC_NS}}}parameter"):
            pname = (_ns_attr(p, AC_NS, "name") or "").strip()
            if pname == "key":
                key = (p.text or "").strip()
            if pname in {"jqlQuery", "jql"}:
                jql = (p.text or "").strip()

        jira_server = os.environ.get("JIRA_SERVER", "https://work.fineres.com").rstrip("/")
        if key:
            href = f"{jira_server}/browse/{quote(key)}"
            return f"[{key}]({href})"
        if jql:
            return f"Jira查询：{jql}"
        return "Jira"

    if name == "status":
        title = ""
        colour = ""
        for p in el.findall(f"{{{AC_NS}}}parameter"):
            pname = (_ns_attr(p, AC_NS, "name") or "").strip()
            if pname == "title":
                title = (p.text or "").strip()
            if pname == "colour":
                colour = (p.text or "").strip()
        label = title or "status"
        if colour:
            return f"[{label} ({colour})]"
        return f"[{label}]"

    if name in {"info", "note", "warning", "tip", "panel"}:
        return _render_admonition_macro(el, ctx, name)

    if name == "html":
        # Confluence 的 html 宏通常会直接存放 HTML 片段（可能是 plain-text-body）
        body = el.find(f"{{{AC_NS}}}plain-text-body")
        html_text = body.text if body is not None and body.text else ""
        html_text = html_text.strip()
        if not html_text:
            return "> HTML（html 宏）：空内容\n\n"
        return f"```html\n{html_text}\n```\n\n"

    if name == "code":
        lang = ""
        for p in el.findall(f"{{{AC_NS}}}parameter"):
            if (_ns_attr(p, AC_NS, "name") or "").strip() == "language":
                lang = (p.text or "").strip()
                break
        body = el.find(f"{{{AC_NS}}}plain-text-body")
        code = body.text if body is not None and body.text else ""
        code = code.rstrip("\n")
        fence = "```" + (lang.strip() if lang else "")
        return f"{fence}\n{code}\n```\n\n"

    if name == "view-file":
        filename = ""
        for p in el.findall(f"{{{AC_NS}}}parameter"):
            if (_ns_attr(p, AC_NS, "name") or "").strip() == "name":
                att = p.find(f".//{{{RI_NS}}}attachment")
                if att is not None:
                    filename = _ns_attr(att, RI_NS, "filename") or ""
        if filename and ctx.page_id:
            url = f"{ctx.server}/download/attachments/{ctx.page_id}/{quote(filename)}"
            return f"[附件: {filename}]({url})\n\n"
        if filename:
            return f"[附件: {filename}]\n\n"
        return "> 附件（view-file 宏）\n\n"

    if name == "expand":
        title = ""
        for p in el.findall(f"{{{AC_NS}}}parameter"):
            if (_ns_attr(p, AC_NS, "name") or "").strip() == "title":
                title = (p.text or "").strip()
        body = el.find(f"{{{AC_NS}}}rich-text-body")
        inner = ""
        if body is not None:
            inner = _render_children(body, ctx, indent=indent, list_kind=None, list_index=1).strip()
        title = title or "展开内容"
        if inner:
            return f"<details>\n<summary>{title}</summary>\n\n{inner}\n\n</details>\n\n"
        return f"<details>\n<summary>{title}</summary>\n\n</details>\n\n"

    if name in {"toc", "children", "livesearch", "contributors"}:
        label = {
            "toc": "目录（toc 宏）",
            "children": "子页面列表（children 宏）",
            "livesearch": "搜索框（livesearch 宏）",
            "contributors": "贡献者（contributors 宏）",
        }.get(name, f"{name} 宏")
        return f"> {label}：建议在 KMS 页面查看\n\n"

    # 未覆盖的宏：保底输出宏名
    return f"> 宏：{name}\n\n"


def _render_ac_link(el: etree._Element, ctx: RenderContext) -> str:
    label = ""
    body = el.find(f"{{{AC_NS}}}plain-text-link-body")
    if body is not None and body.text:
        label = body.text.strip()

    # ri:url
    ri_url = el.find(f".//{{{RI_NS}}}url")
    if ri_url is not None:
        href = _ns_attr(ri_url, RI_NS, "value") or ""
        if not href:
            href = _text(ri_url.text).strip()
        if href:
            return f"[{label or href}]({href})"

    # ri:page
    ri_page = el.find(f".//{{{RI_NS}}}page")
    if ri_page is not None:
        space = _ns_attr(ri_page, RI_NS, "space-key") or ctx.space_key or ""
        title = _ns_attr(ri_page, RI_NS, "content-title") or ""
        if space and title:
            href = f"{ctx.server}/display/{quote(space)}/{quote_plus(title)}"
            return f"[{label or title}]({href})"
        if title:
            return label or title

    # ri:attachment
    ri_att = el.find(f".//{{{RI_NS}}}attachment")
    if ri_att is not None:
        filename = _ns_attr(ri_att, RI_NS, "filename") or ""
        if filename and ctx.page_id:
            href = f"{ctx.server}/download/attachments/{ctx.page_id}/{quote(filename)}"
            return f"[{label or filename}]({href})"
        if filename:
            return label or filename

    # fallback: 尝试渲染里面的文字
    inner = _render_children(el, ctx, indent=0, list_kind=None, list_index=1).strip()
    return inner


def _render_ac_image(el: etree._Element, ctx: RenderContext) -> str:
    ri_att = el.find(f".//{{{RI_NS}}}attachment")
    if ri_att is not None:
        filename = _ns_attr(ri_att, RI_NS, "filename") or ""
        if not filename:
            return ""
        if ctx.page_id:
            href = f"{ctx.server}/download/attachments/{ctx.page_id}/{quote(filename)}"
            return f"![{filename}]({href})\n\n"
        return f"![{filename}]\n\n"

    ri_url = el.find(f".//{{{RI_NS}}}url")
    if ri_url is not None:
        href = _ns_attr(ri_url, RI_NS, "value") or ""
        if not href:
            href = _text(ri_url.text).strip()
        if href:
            label = href
            return f"![{label}]({href})\n\n"

    return ""


def _as_blockquote(text: str) -> str:
    lines = [ln.rstrip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln.strip() != ""]
    if not lines:
        return ""
    return "\n".join(["> " + ln for ln in lines])


def _indent_lines(text: str, pad: str) -> str:
    return "\n".join([pad + ln if ln else "" for ln in text.splitlines()])


def _indent_bullet(content: str, first_prefix: str, follow_indent: int) -> str:
    # content 可能有多行；第一行贴在 prefix 后，后续行用 follow_indent 进行缩进
    lines = [ln.rstrip() for ln in content.splitlines()]
    if not lines:
        return first_prefix.rstrip()
    first = first_prefix + lines[0].lstrip()
    if len(lines) == 1:
        return first.rstrip()
    pad = " " * follow_indent
    tail = "\n".join([pad + ln for ln in lines[1:] if ln != ""])
    if tail:
        return first.rstrip() + "\n" + tail.rstrip()
    return first.rstrip()


def _render_li_parts(el: etree._Element, ctx: RenderContext, indent: int) -> Tuple[str, List[str]]:
    # li 内容分为两部分：
    # 1) “主文本”（不含嵌套 ul/ol），尽量渲染成多行文本
    # 2) 嵌套块（ul/ol 等），单独渲染并缩进
    parts: List[str] = []
    nested_blocks: List[str] = []

    def add_text(t: str) -> None:
        if t:
            parts.append(t)

    if el.text:
        add_text(_text(el.text))

    for child in el:
        _, tag = _local_tag(child)
        if tag in {"ul", "ol"}:
            nested_blocks.append(_render_node(child, ctx, indent=indent + 2, list_kind=None, list_index=1))
        else:
            rendered = _render_node(child, ctx, indent=indent + 2, list_kind=None, list_index=1)
            add_text(rendered)
        if child.tail:
            add_text(_text(child.tail))

    content = "".join(parts)
    content = re.sub(r"\n{3,}", "\n\n", content).strip()
    return content, nested_blocks


def _escape_table_cell(s: str) -> str:
    s = (s or "").replace("|", "\\|").replace("\n", "<br/>").strip()
    return s


def _table_to_grid(el: etree._Element, ctx: RenderContext) -> List[List[str]]:
    # 支持 rowspan/colspan：用展开网格的方式生成 Markdown 表格（Markdown 不支持合并单元格）
    rows_el = el.findall(".//tr")
    if not rows_el:
        return []

    # 先算最大列数（考虑 colspan）
    def colspan(cell: etree._Element) -> int:
        v = cell.get("colspan")
        try:
            return max(1, int(v)) if v else 1
        except Exception:
            return 1

    max_cols = 0
    for tr in rows_el:
        c = 0
        for cell in list(tr):
            _, tag = _local_tag(cell)
            if tag not in {"td", "th"}:
                continue
            c += colspan(cell)
        max_cols = max(max_cols, c)
    max_cols = max(1, max_cols)

    occupied: Dict[Tuple[int, int], bool] = {}
    grid: List[List[str]] = []

    for r_idx, tr in enumerate(rows_el):
        row = [""] * max_cols
        c_idx = 0

        def skip_occupied() -> None:
            nonlocal c_idx
            while c_idx < max_cols and occupied.get((r_idx, c_idx), False):
                c_idx += 1

        skip_occupied()
        for cell in list(tr):
            _, tag = _local_tag(cell)
            if tag not in {"td", "th"}:
                continue
            skip_occupied()
            if c_idx >= max_cols:
                break

            cs = colspan(cell)
            rs_raw = cell.get("rowspan")
            try:
                rs = max(1, int(rs_raw)) if rs_raw else 1
            except Exception:
                rs = 1

            text = _render_children(cell, ctx, indent=0, list_kind=None, list_index=1)
            text = re.sub(r"\s+", " ", text).strip()
            row[c_idx] = text

            # 标记 colspan 占用
            for k in range(cs):
                if k != 0 and c_idx + k < max_cols:
                    row[c_idx + k] = ""
                # 标记 rowspan 占用
                if rs > 1:
                    for rr in range(1, rs):
                        if r_idx + rr < len(rows_el) and c_idx + k < max_cols:
                            occupied[(r_idx + rr, c_idx + k)] = True

            c_idx += cs

        grid.append(row)

    # 去掉全空行
    cleaned = [r for r in grid if any(c.strip() for c in r)]
    return cleaned


def _render_admonition_macro(el: etree._Element, ctx: RenderContext, name: str) -> str:
    title = ""
    for p in el.findall(f"{{{AC_NS}}}parameter"):
        if (_ns_attr(p, AC_NS, "name") or "").strip() == "title":
            title = (p.text or "").strip()
            break

    body = el.find(f"{{{AC_NS}}}rich-text-body")
    inner = ""
    if body is not None:
        inner = _render_children(body, ctx, indent=0, list_kind=None, list_index=1).strip()

    kind = name.upper()
    head = title or kind
    if not inner:
        return f"> {head}\n\n"
    # GitHub 风格的 admonition 不一定在所有渲染器可用，使用普通引用块更通用
    text = f"**{head}**\n\n{inner}".strip()
    return _as_blockquote(text) + "\n\n"


def _render_embedded_html(el: etree._Element) -> str:
    # 原样输出为 html 代码块，避免误解析
    try:
        raw = etree.tostring(el, encoding="unicode")
    except Exception:
        raw = "".join(el.itertext())
    raw = raw.strip()
    if not raw:
        return ""
    return f"```html\n{raw}\n```\n\n"
