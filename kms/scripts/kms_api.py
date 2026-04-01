#!/usr/bin/env python3
"""
KMS（Confluence）REST API 封装

目标：
- 少依赖：只用 requests
- 功能聚焦：空间/页面的增删改查 + 基础搜索
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote

import requests

from common import KmsAuth, build_session, require_ok, safe_json


@dataclass(frozen=True)
class PageRef:
    """页面引用"""

    id: str
    title: str
    space_key: str
    webui: Optional[str]


class KmsClient:
    """KMS API 客户端"""

    def __init__(self, auth: KmsAuth, timeout_seconds: int = 30):
        self.auth = auth
        self.session = build_session(timeout_seconds=timeout_seconds)

    def _url(self, path: str) -> str:
        return f"{self.auth.server}{path}"

    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        url = self._url(path)
        return self.session.request(method, url, auth=(self.auth.username, self.auth.password), **kwargs)

    def get_current_user(self) -> Dict[str, Any]:
        resp = self._request("GET", "/rest/api/user/current")
        require_ok(resp, "获取当前用户")
        return safe_json(resp)

    def list_spaces(self, limit: int = 50) -> List[Dict[str, Any]]:
        resp = self._request("GET", f"/rest/api/space?limit={int(limit)}")
        require_ok(resp, "列出空间")
        return safe_json(resp).get("results", [])

    def get_space(self, space_key: str) -> Dict[str, Any]:
        resp = self._request("GET", f"/rest/api/space/{quote(space_key)}")
        require_ok(resp, f"获取空间 {space_key}")
        return safe_json(resp)

    def list_pages_in_space(self, space_key: str, limit: int = 25, start: int = 0) -> List[PageRef]:
        resp = self._request(
            "GET",
            f"/rest/api/space/{quote(space_key)}/content?type=page&limit={int(limit)}&start={int(start)}",
        )
        require_ok(resp, f"列出空间页面 {space_key}")
        payload = safe_json(resp)
        page_section = payload.get("page") or {}
        results = page_section.get("results") or []

        refs: List[PageRef] = []
        for r in results:
            refs.append(
                PageRef(
                    id=str(r.get("id")),
                    title=str(r.get("title") or ""),
                    space_key=str(space_key),
                    webui=(r.get("_links") or {}).get("webui"),
                )
            )
        return refs

    def search_content(
        self,
        cql: str,
        limit: int = 10,
        start: int = 0,
        expand: Optional[str] = None,
    ) -> Dict[str, Any]:
        q = quote(cql, safe="")
        expand_q = f"&expand={quote(expand, safe=',')}" if expand else ""
        resp = self._request(
            "GET",
            f"/rest/api/content/search?cql={q}&limit={int(limit)}&start={int(start)}{expand_q}",
        )
        require_ok(resp, "搜索内容")
        return safe_json(resp)

    def get_content(self, content_id: str, expand: str = "version,space,container,body.storage") -> Dict[str, Any]:
        resp = self._request("GET", f"/rest/api/content/{quote(content_id)}?expand={quote(expand, safe=',')}")
        require_ok(resp, f"获取内容 {content_id}")
        return safe_json(resp)

    def get_page(self, page_id: str, expand: str = "space,version,ancestors,body.storage") -> Dict[str, Any]:
        resp = self._request("GET", f"/rest/api/content/{quote(page_id)}?expand={quote(expand, safe=',')}")
        require_ok(resp, f"获取页面 {page_id}")
        return safe_json(resp)

    def find_pages_by_title(self, title: str, space_key: Optional[str], limit: int = 10) -> List[PageRef]:
        params = [
            f"title={quote(title)}",
            "type=page",
            f"limit={int(limit)}",
        ]
        if space_key:
            params.append(f"spaceKey={quote(space_key)}")
        resp = self._request("GET", "/rest/api/content?" + "&".join(params))
        require_ok(resp, "按标题查找页面")
        results = safe_json(resp).get("results", [])
        refs: List[PageRef] = []
        for r in results:
            space = r.get("space", {}) or {}
            refs.append(
                PageRef(
                    id=str(r.get("id")),
                    title=str(r.get("title") or ""),
                    space_key=str(space.get("key") or ""),
                    webui=(r.get("_links") or {}).get("webui"),
                )
            )
        return refs

    def create_page(
        self,
        space_key: str,
        title: str,
        storage_value: str,
        parent_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "type": "page",
            "title": title,
            "space": {"key": space_key},
            "body": {"storage": {"value": storage_value, "representation": "storage"}},
        }
        if parent_id:
            payload["ancestors"] = [{"id": str(parent_id)}]
        resp = self._request(
            "POST",
            "/rest/api/content",
            headers={"Content-Type": "application/json"},
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        )
        require_ok(resp, "创建页面")
        return safe_json(resp)

    def update_page(
        self,
        page_id: str,
        new_title: Optional[str],
        storage_value: str,
    ) -> Dict[str, Any]:
        current = self.get_page(page_id, expand="space,version")
        version = (current.get("version") or {}).get("number")
        if not isinstance(version, int):
            raise SystemExit("✗ 获取页面版本失败，无法更新")

        title = new_title if new_title is not None else current.get("title")
        space_key = (current.get("space") or {}).get("key")
        if not title or not space_key:
            raise SystemExit("✗ 获取页面 title/space 失败，无法更新")

        payload: Dict[str, Any] = {
            "id": str(page_id),
            "type": "page",
            "title": title,
            "space": {"key": space_key},
            "version": {"number": int(version) + 1},
            "body": {"storage": {"value": storage_value, "representation": "storage"}},
        }

        resp = self._request(
            "PUT",
            f"/rest/api/content/{quote(page_id)}",
            headers={"Content-Type": "application/json"},
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        )
        require_ok(resp, "更新页面")
        return safe_json(resp)

    def move_page(
        self,
        page_id: str,
        new_parent_id: str,
        new_space_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        移动页面到新父节点（通过更新 ancestors 实现）

        注意：
        - 这是“更新页面”的一种特殊形式：version 会 +1
        - 是否允许跨空间移动取决于 Confluence 配置与权限
        """
        current = self.get_page(page_id, expand="space,version,body.storage")
        version = (current.get("version") or {}).get("number")
        if not isinstance(version, int):
            raise SystemExit("✗ 获取页面版本失败，无法移动")

        title = current.get("title")
        if not title:
            raise SystemExit("✗ 获取页面 title 失败，无法移动")

        space_key = new_space_key or (current.get("space") or {}).get("key")
        if not space_key:
            raise SystemExit("✗ 获取页面 space 失败，无法移动")

        body = (current.get("body") or {}).get("storage") or {}
        storage_value = body.get("value") or ""

        payload: Dict[str, Any] = {
            "id": str(page_id),
            "type": "page",
            "title": title,
            "space": {"key": space_key},
            "version": {"number": int(version) + 1},
            "ancestors": [{"id": str(new_parent_id)}],
            "body": {"storage": {"value": storage_value, "representation": "storage"}},
        }

        resp = self._request(
            "PUT",
            f"/rest/api/content/{quote(page_id)}",
            headers={"Content-Type": "application/json"},
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        )
        require_ok(resp, "移动页面")
        return safe_json(resp)

    def copy_page(
        self,
        source_page_id: str,
        target_space_key: str,
        new_title: str,
        target_parent_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        复制页面（仅复制正文 storage；不复制子页面/权限等）
        """
        src = self.get_page(source_page_id, expand="space,body.storage")
        body = (src.get("body") or {}).get("storage") or {}
        storage_value = body.get("value") or ""
        return self.create_page(
            space_key=target_space_key,
            title=new_title,
            storage_value=storage_value,
            parent_id=target_parent_id,
        )

    def find_direct_child_page(self, parent_id: str, title: str) -> Optional[PageRef]:
        # CQL: parent=<id> 表示直接父节点（比 ancestor 更严格）
        t = title.replace('"', '\\"')
        cql = f'type=page and parent={int(parent_id)} and title="{t}"'
        result = self.search_content(cql, limit=2, start=0, expand=None)
        results = result.get("results", [])
        if not results:
            return None
        r = results[0]
        space = r.get("space") or {}
        return PageRef(
            id=str(r.get("id")),
            title=str(r.get("title") or ""),
            space_key=str(space.get("key") or ""),
            webui=(r.get("_links") or {}).get("webui"),
        )

    def delete_page(self, page_id: str) -> None:
        resp = self._request("DELETE", f"/rest/api/content/{quote(page_id)}")
        require_ok(resp, "删除页面")

    def list_attachments(self, page_id: str, limit: int = 50, start: int = 0) -> Dict[str, Any]:
        resp = self._request(
            "GET",
            f"/rest/api/content/{quote(page_id)}/child/attachment?limit={int(limit)}&start={int(start)}",
        )
        require_ok(resp, "列出附件")
        return safe_json(resp)

    def upload_attachment(
        self,
        page_id: str,
        file_path: str,
        filename: Optional[str] = None,
        comment: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        上传附件到页面（同名会生成新版本）

        说明：
        - Confluence Server 通常需要 `X-Atlassian-Token: no-check` 才能通过 CSRF 校验
        """
        filename = filename or file_path.split("/")[-1]
        data: Dict[str, Any] = {}
        if comment:
            data["comment"] = comment
        with open(file_path, "rb") as f:
            files = {"file": (filename, f)}
            resp = self._request(
                "POST",
                f"/rest/api/content/{quote(page_id)}/child/attachment",
                headers={"X-Atlassian-Token": "no-check"},
                files=files,
                data=data,
            )
            require_ok(resp, "上传附件")
            return safe_json(resp)

    def download_attachment_to_file(self, download_path: str, out_path: str) -> None:
        """
        下载附件到本地文件

        Args:
            download_path: attachment 的 `_links.download`（通常以 /download/... 开头）或完整 URL
            out_path: 本地文件路径
        """
        url = download_path
        if url.startswith("/"):
            url = f"{self.auth.server}{url}"
        resp = self.session.get(url, auth=(self.auth.username, self.auth.password), stream=True)
        require_ok(resp, "下载附件")
        with open(out_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=1024 * 128):
                if chunk:
                    f.write(chunk)
