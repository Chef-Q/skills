#!/usr/bin/env python3
"""
下载 Jira Issue 附件到临时目录

支持：
- 下载指定 issue 的全部附件到本地临时目录
- 如果附件为 zip 文件，自动解压到同一临时目录内
- 处理结束后可执行 cleanup 清理临时目录（建议总是清理）
"""

import warnings

# 兼容本机 Python/SSL 组合导致的 urllib3 噪音告警，避免污染脚本输出
warnings.filterwarnings("ignore", message="urllib3 v2 only supports OpenSSL*", category=Warning)

import argparse
import os
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from common import connect_jira


_TMP_MARKER_FILENAME = ".jira_attachments_tmp"


def _normalize_issue_key(issue_key: str) -> str:
    return issue_key.strip().upper()


def _safe_filename(name: str) -> str:
    safe = Path(name).name.strip()
    if not safe:
        return "attachment"
    return safe.replace("\x00", "")


def _dedupe_target_path(dir_path: Path, filename: str) -> Path:
    base = Path(filename).stem
    suffix = Path(filename).suffix

    candidate = dir_path / filename
    if not candidate.exists():
        return candidate

    for i in range(1, 10_000):
        candidate = dir_path / f"{base}__{i}{suffix}"
        if not candidate.exists():
            return candidate

    raise RuntimeError(f"无法为文件名生成不冲突路径: {filename}")


def _is_under_dir(path: Path, base_dir: Path) -> bool:
    try:
        path.resolve().relative_to(base_dir.resolve())
        return True
    except Exception:
        return False


def _safe_extract_zip(zip_path: Path, dest_dir: Path) -> List[Path]:
    extracted: List[Path] = []
    with zipfile.ZipFile(zip_path) as zf:
        for member in zf.infolist():
            member_name = member.filename
            if not member_name or member_name.endswith("/"):
                continue

            target_path = (dest_dir / member_name).resolve()
            if not _is_under_dir(target_path, dest_dir):
                raise RuntimeError(f"zip 解压路径非法（疑似 zip-slip）: {member_name}")

            target_path.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member, "r") as src, open(target_path, "wb") as dst:
                shutil.copyfileobj(src, dst)
            extracted.append(target_path)
    return extracted


def _ensure_marker(dir_path: Path, issue_key: str) -> None:
    marker = dir_path / _TMP_MARKER_FILENAME
    marker.write_text(f"issue={issue_key}\n", encoding="utf-8")


def _validate_tmp_dir(dir_path: Path) -> None:
    if not dir_path.exists() or not dir_path.is_dir():
        raise RuntimeError(f"目录不存在或不是目录: {dir_path}")
    marker = dir_path / _TMP_MARKER_FILENAME
    if not marker.exists():
        raise RuntimeError(f"拒绝清理未标记目录（缺少 {_TMP_MARKER_FILENAME}）: {dir_path}")


def _download_attachments(
    jira,
    issue_key: str,
    dir_path: Path,
    unzip: bool,
) -> Tuple[List[Path], Dict[Path, List[Path]]]:
    issue = jira.issue(issue_key, fields="attachment,summary")
    attachments = getattr(issue.fields, "attachment", []) or []

    downloaded: List[Path] = []
    extracted_map: Dict[Path, List[Path]] = {}

    for attachment in attachments:
        filename = _safe_filename(getattr(attachment, "filename", "attachment"))
        target_path = _dedupe_target_path(dir_path, filename)
        try:
            content = attachment.get()
        except Exception as e:
            print(f"✗ 附件下载失败: {filename} - {e}", file=sys.stderr)
            continue

        target_path.write_bytes(content)
        downloaded.append(target_path)

        if not unzip:
            continue

        if target_path.suffix.lower() != ".zip":
            continue

        if not zipfile.is_zipfile(target_path):
            continue

        unzip_dir = dir_path / f"{target_path.stem}__unzipped"
        unzip_dir.mkdir(parents=True, exist_ok=True)
        extracted_map[target_path] = _safe_extract_zip(target_path, unzip_dir)

    return downloaded, extracted_map


def cmd_download(args: argparse.Namespace) -> int:
    issue_key = _normalize_issue_key(args.issue_key)

    if not args.username or not args.password:
        print("✗ 请设置 JIRA_USERNAME 和 JIRA_PASSWORD 环境变量，或使用 --username 和 --password 参数", file=sys.stderr)
        return 1

    jira = connect_jira(args.server, args.username, args.password)

    if args.dir:
        tmp_dir = Path(args.dir).expanduser().resolve()
        tmp_dir.mkdir(parents=True, exist_ok=True)
        created_tmp = False
    else:
        tmp_dir = Path(tempfile.mkdtemp(prefix=f"jira_{issue_key}_"))
        created_tmp = True

    try:
        _ensure_marker(tmp_dir, issue_key)
        downloaded, extracted_map = _download_attachments(jira, issue_key, tmp_dir, unzip=(not args.no_unzip))

        print(f"ATTACHMENTS_DIR: {tmp_dir}")
        print(f"Issue: {issue_key}")
        if args.dir:
            print("Mode: user-dir")
        else:
            print("Mode: temp-dir")

        if not downloaded:
            print("Attachments: 0")
            return 0

        print(f"Attachments: {len(downloaded)}")
        for p in downloaded:
            size = p.stat().st_size if p.exists() else 0
            print(f"- {p.name} ({size} bytes)")
            extracted = extracted_map.get(p)
            if extracted:
                print(f"  -> unzipped: {p.stem}__unzipped/ ({len(extracted)} files)")

        return 0
    except Exception as e:
        print(f"✗ 下载附件失败: {e}", file=sys.stderr)
        if created_tmp:
            shutil.rmtree(tmp_dir, ignore_errors=True)
        return 1


def cmd_cleanup(args: argparse.Namespace) -> int:
    dir_path = Path(args.dir).expanduser().resolve()
    try:
        _validate_tmp_dir(dir_path)
        shutil.rmtree(dir_path, ignore_errors=True)
        print(f"已清理: {dir_path}")
        return 0
    except Exception as e:
        print(f"✗ 清理失败: {e}", file=sys.stderr)
        return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="下载 Jira Issue 附件到本地临时目录")

    # 连接参数
    parser.add_argument("--server", default=os.getenv("JIRA_SERVER", "https://work.fineres.com/"), help="Jira 服务器地址")
    parser.add_argument("--username", default=os.getenv("JIRA_USERNAME"), help="Jira 用户名")
    parser.add_argument("--password", default=os.getenv("JIRA_PASSWORD"), help="Jira 密码")

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    parser_download = subparsers.add_parser("download", help="下载指定 issue 的附件")
    parser_download.add_argument("issue_key", help="Issue key (例如: BI-12345)")
    parser_download.add_argument("--dir", help="输出目录；不传则自动创建临时目录")
    parser_download.add_argument("--no-unzip", action="store_true", help="不自动解压 zip 附件")
    parser_download.set_defaults(func=cmd_download)

    parser_cleanup = subparsers.add_parser("cleanup", help="清理附件临时目录（仅允许清理带标记目录）")
    parser_cleanup.add_argument("dir", help="download 输出的 ATTACHMENTS_DIR 路径")
    parser_cleanup.set_defaults(func=cmd_cleanup)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return 1

    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
