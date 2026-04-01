#!/usr/bin/env python3
"""
KMS（Confluence）CLI - 基础增删改查工具

功能：
- 空间：列出/查看
- 页面：创建/更新/删除/查看（支持输出 Markdown）
- 搜索：CQL 搜索
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Dict, Optional, Sequence

from common import default_space, load_auth
from kms_api import KmsClient
from front_matter import parse_front_matter, upsert_front_matter_key
from kms_links import page_id_from_any
from markdown_to_storage import LocalImage, markdown_to_storage
from storage_to_md import RenderContext, storage_to_markdown


def _read_text(path: Optional[str]) -> str:
    if not path:
        return ""
    return Path(path).expanduser().read_text(encoding="utf-8")


def _text_to_storage(text: str) -> str:
    text = text.replace("\r\n", "\n").rstrip()
    if not text:
        return "<p></p>"

    paras = []
    buf = []
    for line in text.split("\n"):
        if not line.strip():
            if buf:
                paras.append("\n".join(buf))
                buf = []
            continue
        buf.append(line)
    if buf:
        paras.append("\n".join(buf))

    out = []
    for p in paras:
        escaped = html.escape(p)
        escaped = escaped.replace("\n", "<br/>")
        out.append(f"<p>{escaped}</p>")
    return "".join(out)


def _webui_url(server: str, webui_path: Optional[str], page_id: str) -> str:
    if webui_path:
        return f"{server}{webui_path}"
    return f"{server}/pages/viewpage.action?pageId={page_id}"


def cmd_info(client: KmsClient, args: argparse.Namespace) -> int:
    user = client.get_current_user()
    space_key = args.space or default_space()
    space = client.get_space(space_key)
    print(f"server: {client.auth.server}")
    print(f"user: {user.get('displayName')} ({user.get('username')})")
    print(f"default_space: {space_key} ({space.get('name')})")
    return 0


def cmd_space_ls(client: KmsClient, args: argparse.Namespace) -> int:
    spaces = client.list_spaces(limit=args.limit)
    for s in spaces:
        key = s.get("key")
        name = s.get("name")
        webui = (s.get("_links") or {}).get("webui")
        url = f"{client.auth.server}{webui}" if webui else ""
        print(f"{key}\t{name}\t{url}")
    return 0


def cmd_page_get(client: KmsClient, args: argparse.Namespace) -> int:
    page_id = page_id_from_any(client, args.id)
    page = client.get_page(page_id, expand="space,version,ancestors,body.storage")
    title = page.get("title")
    space_key = (page.get("space") or {}).get("key")
    webui = (page.get("_links") or {}).get("webui")
    server = client.auth.server

    if args.format == "json":
        print(json.dumps(page, ensure_ascii=False, indent=2))
        return 0

    storage = (page.get("body") or {}).get("storage") or {}
    value = storage.get("value") or ""
    if args.format == "storage":
        print(value)
        return 0

    ctx = RenderContext(server=server, page_id=str(page.get("id")), space_key=space_key)
    md = storage_to_markdown(value, ctx)
    print(f"# {title}\n")
    print(f"- space: {space_key}")
    print(f"- id: {page.get('id')}")
    print(f"- version: {(page.get('version') or {}).get('number')}")
    print(f"- webui: {_webui_url(server, webui, str(page.get('id')))}\n")
    print(md.rstrip())
    return 0


def cmd_page_find(client: KmsClient, args: argparse.Namespace) -> int:
    space_key = args.space or default_space()
    refs = client.find_pages_by_title(args.title, space_key=space_key, limit=args.limit)
    if not refs:
        print("未找到页面")
        return 0
    for r in refs:
        print(f"{r.id}\t{r.space_key}\t{r.title}\t{_webui_url(client.auth.server, r.webui, r.id)}")
    return 0


def cmd_page_create(client: KmsClient, args: argparse.Namespace) -> int:
    if not args.yes:
        print("✗ 创建页面需要显式确认：请加 --yes", file=sys.stderr)
        return 2
    space_key = args.space or default_space()
    body_text = _read_text(args.body_file) if args.body_file else (args.body or "")
    images_root = _resolve_images_root(args.images_root, args.body_file)
    if args.body_format == "storage":
        storage_value = body_text
        convert = None
    elif args.body_format == "md":
        convert = markdown_to_storage(body_text, images_root=images_root)
        storage_value = convert.storage
    else:
        storage_value = _text_to_storage(body_text)
        convert = None

    created = client.create_page(space_key=space_key, title=args.title, storage_value=storage_value, parent_id=args.parent_id)
    page_id = str(created.get("id"))
    webui = (created.get("_links") or {}).get("webui")

    if convert and not args.no_upload_images:
        _upload_images(client, page_id, convert.local_images)

    print(f"✓ created: {page_id}")
    print(f"webui: {_webui_url(client.auth.server, webui, page_id)}")
    return 0


def cmd_page_update(client: KmsClient, args: argparse.Namespace) -> int:
    if not args.yes:
        print("✗ 更新页面需要显式确认：请加 --yes", file=sys.stderr)
        return 2
    body_text = _read_text(args.body_file) if args.body_file else (args.body or "")
    images_root = _resolve_images_root(args.images_root, args.body_file)
    if args.body_format == "storage":
        storage_value = body_text
        convert = None
    elif args.body_format == "md":
        convert = markdown_to_storage(body_text, images_root=images_root)
        storage_value = convert.storage
    else:
        storage_value = _text_to_storage(body_text)
        convert = None

    if convert and not args.no_upload_images:
        _upload_images(client, args.id, convert.local_images)

    updated = client.update_page(page_id=args.id, new_title=args.title, storage_value=storage_value)
    page_id = str(updated.get("id"))
    webui = (updated.get("_links") or {}).get("webui")
    print(f"✓ updated: {page_id}")
    print(f"webui: {_webui_url(client.auth.server, webui, page_id)}")
    return 0


def cmd_page_delete(client: KmsClient, args: argparse.Namespace) -> int:
    if not args.yes:
        print("✗ 删除需要显式确认：请加 --yes", file=sys.stderr)
        return 2
    client.delete_page(args.id)
    print(f"✓ deleted: {args.id}")
    return 0


def cmd_page_move(client: KmsClient, args: argparse.Namespace) -> int:
    if not args.yes:
        print("✗ 移动页面需要显式确认：请加 --yes", file=sys.stderr)
        return 2
    moved = client.move_page(args.id, new_parent_id=args.parent_id, new_space_key=args.space)
    page_id = str(moved.get("id"))
    webui = (moved.get("_links") or {}).get("webui")
    print(f"✓ moved: {page_id}")
    print(f"webui: {_webui_url(client.auth.server, webui, page_id)}")
    return 0


def _default_copy_title(title: str) -> str:
    t = title.strip() if title else "Untitled"
    return f"{t} (copy)"


def cmd_page_copy(client: KmsClient, args: argparse.Namespace) -> int:
    if not args.yes:
        print("✗ 复制页面需要显式确认：请加 --yes", file=sys.stderr)
        return 2
    target_space = args.space or default_space()
    if not args.title:
        src = client.get_page(args.id, expand="title")
        args.title = _default_copy_title(str(src.get("title") or ""))

    created = client.copy_page(
        source_page_id=args.id,
        target_space_key=target_space,
        new_title=args.title,
        target_parent_id=args.parent_id,
    )
    new_page_id = str(created.get("id"))
    webui = (created.get("_links") or {}).get("webui")

    if args.with_attachments:
        payload = client.list_attachments(args.id, limit=500, start=0)
        results = payload.get("results", [])
        for a in results:
            download = (a.get("_links") or {}).get("download") or ""
            filename = str(a.get("title") or "")
            if not download or not filename:
                continue
            # 直接走 download URL 到临时文件，再上传到新页面
            import tempfile

            with tempfile.TemporaryDirectory(prefix="kms-copy-att-") as tmp:
                tmp_path = Path(tmp) / filename
                client.download_attachment_to_file(download, str(tmp_path))
                client.upload_attachment(new_page_id, str(tmp_path), filename=filename)

    print(f"✓ copied: {new_page_id}")
    print(f"webui: {_webui_url(client.auth.server, webui, new_page_id)}")
    return 0


def cmd_search(client: KmsClient, args: argparse.Namespace) -> int:
    result = client.search_content(args.cql, limit=args.limit, start=args.start)
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    for r in result.get("results", []):
        rid = str(r.get("id"))
        title = r.get("title")
        space_key = (r.get("space") or {}).get("key") if isinstance(r.get("space"), dict) else ""
        webui = (r.get("_links") or {}).get("webui")
        print(f"{rid}\t{space_key}\t{title}\t{_webui_url(client.auth.server, webui, rid)}")
    return 0


def _canonical_page_url(server: str, page_id: str) -> str:
    return f"{server}/pages/viewpage.action?pageId={page_id}"


def cmd_publish(client: KmsClient, args: argparse.Namespace) -> int:
    md_path = Path(args.file).expanduser()
    if not md_path.exists() or not md_path.is_file():
        print(f"✗ Markdown 文件不存在: {md_path}", file=sys.stderr)
        return 2

    raw = md_path.read_text(encoding="utf-8")
    fm = parse_front_matter(raw)
    kms_parent = (fm.values.get("kms") or "").strip()
    kms_url = (fm.values.get("kms_url") or "").strip()

    if not kms_parent:
        print("✗ Markdown 顶部 front matter 必须包含 `kms:`（父页面链接）", file=sys.stderr)
        return 2

    title = args.title or md_path.stem
    images_root = _resolve_images_root(args.images_root, str(md_path))

    convert = markdown_to_storage(fm.body, images_root=images_root)
    storage_value = convert.storage

    target_page_id: Optional[str] = None
    created = False

    if kms_url:
        target_page_id = page_id_from_any(client, kms_url)
    else:
        parent_id = page_id_from_any(client, kms_parent)
        existing = client.find_direct_child_page(parent_id, title=title)
        if existing:
            target_page_id = existing.id
        else:
            if not args.yes:
                print("✗ 将创建新页面，需显式确认：请加 --yes", file=sys.stderr)
                return 2
            created_page = client.create_page(
                space_key=args.space or default_space(),
                title=title,
                storage_value=storage_value,
                parent_id=parent_id,
            )
            target_page_id = str(created_page.get("id"))
            created = True

    if not target_page_id:
        print("✗ 无法确定目标页面 id", file=sys.stderr)
        return 1

    # 更新既有页面
    if not created:
        if not args.yes:
            print("✗ 将更新已有页面，需显式确认：请加 --yes", file=sys.stderr)
            return 2
        client.update_page(page_id=target_page_id, new_title=title, storage_value=storage_value)

    if not args.no_upload_images and convert.local_images:
        _upload_images(client, target_page_id, convert.local_images)

    # 回写 kms_url（无论创建/更新，最终都写入 canonical url，便于后续直接更新）
    new_url = _canonical_page_url(client.auth.server, target_page_id)
    updated_md = upsert_front_matter_key(raw, "kms_url", new_url, after_key="kms")
    if updated_md != raw:
        md_path.write_text(updated_md, encoding="utf-8")

    action = "created" if created else "updated"
    print(f"✓ {action}: {target_page_id}")
    print(f"kms_url: {new_url}")
    return 0


def cmd_attachment_ls(client: KmsClient, args: argparse.Namespace) -> int:
    payload = client.list_attachments(args.page_id, limit=args.limit, start=args.start)
    results = payload.get("results", [])
    if args.format == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    for a in results:
        aid = str(a.get("id"))
        title = str(a.get("title") or "")
        version = (a.get("version") or {}).get("number")
        download = (a.get("_links") or {}).get("download") or ""
        url = f"{client.auth.server}{download}" if download.startswith("/") else download
        print(f"{aid}\t{title}\t{version}\t{url}")
    return 0


def cmd_attachment_upload(client: KmsClient, args: argparse.Namespace) -> int:
    if not args.yes:
        print("✗ 上传附件需要显式确认：请加 --yes", file=sys.stderr)
        return 2
    resp = client.upload_attachment(args.page_id, args.file, filename=args.name, comment=args.comment)
    if args.format == "json":
        print(json.dumps(resp, ensure_ascii=False, indent=2))
        return 0
    results = resp.get("results", [])
    if not results:
        print("✓ uploaded")
        return 0
    a = results[0]
    aid = str(a.get("id"))
    title = str(a.get("title") or "")
    download = (a.get("_links") or {}).get("download") or ""
    url = f"{client.auth.server}{download}" if download.startswith("/") else download
    print(f"✓ uploaded: {aid}\t{title}\t{url}")
    return 0


def _pick_attachment_by_name(results: Sequence[Dict], filename: str) -> Optional[Dict]:
    matches = [r for r in results if str(r.get("title") or "") == filename]
    if not matches:
        return None
    def ver(x: Dict) -> int:
        v = (x.get("version") or {}).get("number")
        return int(v) if isinstance(v, int) else 0
    matches.sort(key=ver, reverse=True)
    return matches[0]


def cmd_attachment_download(client: KmsClient, args: argparse.Namespace) -> int:
    attachment: Optional[Dict] = None
    if args.id:
        attachment = client.get_content(args.id, expand="version,container")
    else:
        if not args.page_id or not args.name:
            print("✗ 下载附件需要 --id 或同时提供 --page-id + --name", file=sys.stderr)
            return 2
        payload = client.list_attachments(args.page_id, limit=max(50, args.limit), start=0)
        attachment = _pick_attachment_by_name(payload.get("results", []), args.name)
        if not attachment:
            print("✗ 未找到附件，请先用 attachment ls 确认文件名", file=sys.stderr)
            return 1

    download = (attachment.get("_links") or {}).get("download") or ""
    if not download:
        print("✗ 附件缺少 download 链接", file=sys.stderr)
        return 1

    filename = str(attachment.get("title") or "") or args.name or "attachment.bin"
    out = Path(args.out).expanduser() if args.out else Path(".")
    if out.is_dir():
        out = out / filename

    if out.exists() and not args.overwrite:
        print(f"✗ 目标文件已存在：{out}（如需覆盖请加 --overwrite）", file=sys.stderr)
        return 2

    out.parent.mkdir(parents=True, exist_ok=True)
    client.download_attachment_to_file(download, str(out))
    print(f"✓ downloaded: {out}")
    return 0


def _resolve_images_root(images_root: Optional[str], body_file: Optional[str]) -> Path:
    if images_root:
        return Path(images_root).expanduser().resolve()
    if body_file:
        return Path(body_file).expanduser().resolve().parent
    return Path(".").resolve()


def _upload_images(client: KmsClient, page_id: str, local_images: Sequence[LocalImage]) -> None:
    # 去重：同一路径只上传一次
    seen = set()
    for img in local_images:
        key = str(img.path) + "|" + str(img.filename)
        if key in seen:
            continue
        seen.add(key)
        client.upload_attachment(page_id, str(img.path), filename=img.filename)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="KMS（Confluence）CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_info = sub.add_parser("info", help="查看当前用户/默认空间信息")
    p_info.add_argument("--space", help="空间 key（默认取 KMS_SPACE / DR）")
    p_info.set_defaults(func=cmd_info)

    p_space = sub.add_parser("space", help="空间相关操作")
    space_sub = p_space.add_subparsers(dest="space_cmd", required=True)
    p_space_ls = space_sub.add_parser("ls", help="列出可见空间")
    p_space_ls.add_argument("--limit", type=int, default=50)
    p_space_ls.set_defaults(func=cmd_space_ls)

    p_page = sub.add_parser("page", help="页面相关操作")
    page_sub = p_page.add_subparsers(dest="page_cmd", required=True)

    p_get = page_sub.add_parser("get", help="查看页面")
    p_get.add_argument("--id", required=True, help="pageId")
    p_get.add_argument("--format", choices=["md", "storage", "json"], default="md")
    p_get.set_defaults(func=cmd_page_get)

    p_find = page_sub.add_parser("find", help="按标题查找页面（同名可能多条）")
    p_find.add_argument("--title", required=True)
    p_find.add_argument("--space", help="空间 key（默认 DR）")
    p_find.add_argument("--limit", type=int, default=10)
    p_find.set_defaults(func=cmd_page_find)

    p_create = page_sub.add_parser("create", help="创建页面")
    p_create.add_argument("--title", required=True)
    p_create.add_argument("--space", help="空间 key（默认 DR）")
    p_create.add_argument("--parent-id", help="父页面 id（可选）")
    p_create.add_argument("--body", help="正文内容（与 --body-file 二选一）")
    p_create.add_argument("--body-file", help="从文件读取正文")
    p_create.add_argument("--body-format", choices=["text", "md", "storage"], default="text")
    p_create.add_argument("--images-root", help="Markdown 图片相对路径的根目录（默认：body-file 所在目录）")
    p_create.add_argument("--no-upload-images", action="store_true", help="Markdown 模式下不上传本地图片")
    p_create.add_argument("--yes", action="store_true", help="确认写操作（创建页面）")
    p_create.set_defaults(func=cmd_page_create)

    p_update = page_sub.add_parser("update", help="更新页面（自动 +1 version）")
    p_update.add_argument("--id", required=True, help="pageId")
    p_update.add_argument("--title", help="新标题（可选）")
    p_update.add_argument("--body", help="新正文（与 --body-file 二选一）")
    p_update.add_argument("--body-file", help="从文件读取新正文")
    p_update.add_argument("--body-format", choices=["text", "md", "storage"], default="text")
    p_update.add_argument("--images-root", help="Markdown 图片相对路径的根目录（默认：body-file 所在目录）")
    p_update.add_argument("--no-upload-images", action="store_true", help="Markdown 模式下不上传本地图片")
    p_update.add_argument("--yes", action="store_true", help="确认写操作（更新页面）")
    p_update.set_defaults(func=cmd_page_update)

    p_delete = page_sub.add_parser("delete", help="删除页面（需要 --yes）")
    p_delete.add_argument("--id", required=True, help="pageId")
    p_delete.add_argument("--yes", action="store_true", help="确认删除")
    p_delete.set_defaults(func=cmd_page_delete)

    p_move = page_sub.add_parser("move", help="移动页面到新父页面（需要 --yes）")
    p_move.add_argument("--id", required=True, help="pageId")
    p_move.add_argument("--parent-id", required=True, help="目标父页面 id")
    p_move.add_argument("--space", help="目标空间 key（可选；默认不变）")
    p_move.add_argument("--yes", action="store_true", help="确认移动（会更新页面 version）")
    p_move.set_defaults(func=cmd_page_move)

    p_copy = page_sub.add_parser("copy", help="复制页面（创建新页；可选复制附件）")
    p_copy.add_argument("--id", required=True, help="源 pageId")
    p_copy.add_argument("--space", help="目标空间 key（默认 DR）")
    p_copy.add_argument("--parent-id", help="目标父页面 id（可选）")
    p_copy.add_argument("--title", help="新页面标题（默认：原标题 + ' (copy)'）")
    p_copy.add_argument("--with-attachments", action="store_true", help="同时复制附件（会产生写操作）")
    p_copy.add_argument("--yes", action="store_true", help="确认写操作（复制/移动/删除等）")
    p_copy.set_defaults(func=cmd_page_copy)

    p_search = sub.add_parser("search", help="CQL 搜索")
    p_search.add_argument("--cql", required=True, help='例如：space=\"DR\" and type=page and text ~ \"插件\"')
    p_search.add_argument("--limit", type=int, default=10)
    p_search.add_argument("--start", type=int, default=0)
    p_search.add_argument("--format", choices=["list", "json"], default="list")
    p_search.set_defaults(func=cmd_search)

    p_pub = sub.add_parser("publish", help="按 front matter 规则发布 Markdown（创建或更新页面）")
    p_pub.add_argument("--file", required=True, help="Markdown 文件路径")
    p_pub.add_argument("--title", help="页面标题（默认使用文件名）")
    p_pub.add_argument("--space", help="目标空间 key（仅创建时使用，默认 DR）")
    p_pub.add_argument("--images-root", help="Markdown 图片相对路径的根目录（默认：md 文件所在目录）")
    p_pub.add_argument("--no-upload-images", action="store_true", help="不上传本地图片")
    p_pub.add_argument("--yes", action="store_true", help="确认写操作（创建/更新）")
    p_pub.set_defaults(func=cmd_publish)

    p_att = sub.add_parser("attachment", help="附件相关操作")
    att_sub = p_att.add_subparsers(dest="att_cmd", required=True)

    p_att_ls = att_sub.add_parser("ls", help="列出页面附件")
    p_att_ls.add_argument("--page-id", required=True, help="pageId")
    p_att_ls.add_argument("--limit", type=int, default=50)
    p_att_ls.add_argument("--start", type=int, default=0)
    p_att_ls.add_argument("--format", choices=["list", "json"], default="list")
    p_att_ls.set_defaults(func=cmd_attachment_ls)

    p_att_up = att_sub.add_parser("upload", help="上传附件到页面")
    p_att_up.add_argument("--page-id", required=True, help="pageId")
    p_att_up.add_argument("--file", required=True, help="本地文件路径")
    p_att_up.add_argument("--name", help="附件文件名（默认用本地文件名）")
    p_att_up.add_argument("--comment", help="上传说明（可选）")
    p_att_up.add_argument("--format", choices=["list", "json"], default="list")
    p_att_up.add_argument("--yes", action="store_true", help="确认写操作（上传附件）")
    p_att_up.set_defaults(func=cmd_attachment_upload)

    p_att_dl = att_sub.add_parser("download", help="下载附件")
    p_att_dl.add_argument("--page-id", help="pageId（用 --name 下载时需要）")
    p_att_dl.add_argument("--name", help="附件文件名（精确匹配，建议先 ls 确认）")
    p_att_dl.add_argument("--id", help="attachment contentId（优先于 --name）")
    p_att_dl.add_argument("--out", help="输出路径（文件或目录；默认当前目录）")
    p_att_dl.add_argument("--overwrite", action="store_true", help="覆盖已存在文件")
    p_att_dl.add_argument("--limit", type=int, default=200, help="按名称查找时的列表拉取上限")
    p_att_dl.set_defaults(func=cmd_attachment_download)

    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    auth = load_auth()
    client = KmsClient(auth)
    return int(args.func(client, args))


if __name__ == "__main__":
    raise SystemExit(main())
