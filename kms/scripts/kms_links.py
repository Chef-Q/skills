#!/usr/bin/env python3
"""
KMS 链接解析工具

支持从多种 Confluence WebUI 链接解析 pageId：
- /pages/viewpage.action?pageId=123
- /x/AbCdE（短链，需请求一次跟随跳转）
- 纯数字字符串（直接视为 pageId）
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional
from urllib.parse import parse_qs, urlparse

from common import require_ok
from kms_api import KmsClient


_RE_DIGITS = re.compile(r"^\d+$")


def _extract_page_id_from_query(url: str) -> Optional[str]:
    try:
        p = urlparse(url)
        qs = parse_qs(p.query)
        pid = qs.get("pageId") or qs.get("pageid") or qs.get("pageID")
        if pid and pid[0] and _RE_DIGITS.match(pid[0]):
            return pid[0]
    except Exception:
        return None
    return None


def page_id_from_any(client: KmsClient, value: str) -> str:
    """
    从 value 解析 pageId；必要时会请求一次进行短链解析
    """
    v = (value or "").strip()
    if not v:
        raise SystemExit("✗ 空的 KMS 链接/ID")

    if _RE_DIGITS.match(v):
        return v

    pid = _extract_page_id_from_query(v)
    if pid:
        return pid

    # 可能是相对路径
    if v.startswith("/"):
        v = f"{client.auth.server}{v}"
        pid = _extract_page_id_from_query(v)
        if pid:
            return pid

    # 尝试短链：跟随跳转，最终 URL 一般会带 pageId
    resp = client.session.get(v, auth=(client.auth.username, client.auth.password), allow_redirects=True)
    require_ok(resp, "解析 KMS 短链")
    final_url = resp.url or ""
    pid = _extract_page_id_from_query(final_url)
    if pid:
        return pid

    raise SystemExit(f"✗ 无法从链接解析 pageId: {value}")

