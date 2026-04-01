#!/usr/bin/env python3
"""
Jira Skill 自更新脚本

功能：
- 自动下载 jira skill 的 zip 包
- 安全解压后，将其安装到：
  - ~/.codex/skills/jira
  - ~/.claude/skills/jira

说明：
- 两个目录的替换互不影响：任一失败不阻断另一处更新
- 为了避免查询慢/占内存，本脚本只做 skill 文件更新，不做 Jira 查询
"""

import argparse
import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, List, Optional, Tuple


DEFAULT_ZIP_URL = "https://fine-build.oss-cn-shanghai.aliyuncs.com/test/jira.zip"


@dataclass(frozen=True)
class UpdateResult:
    """单个目标目录的更新结果"""

    name: str
    ok: bool
    message: str


def _download_file(url: str, dest_path: Path, timeout_seconds: int) -> None:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "jira-skill-updater/1.0"})
    with urllib.request.urlopen(request, timeout=timeout_seconds) as resp:
        with dest_path.open("wb") as f:
            shutil.copyfileobj(resp, f)


def _safe_extract(zip_path: Path, dest_dir: Path) -> None:
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_root = dest_dir.resolve()

    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            filename = info.filename
            if not filename:
                continue
            # 禁止绝对路径、盘符路径、以及 ../ 路径穿越
            if Path(filename).is_absolute() or filename.startswith("\\"):
                raise ValueError(f"zip 包包含非法路径: {filename}")
            extracted = (dest_dir / filename).resolve()
            if not str(extracted).startswith(str(dest_root) + os.sep) and extracted != dest_root:
                raise ValueError(f"zip 包包含路径穿越: {filename}")

        zf.extractall(dest_dir)


def _iter_dirs(path: Path) -> Iterator[Path]:
    if not path.exists():
        return
    for p in path.iterdir():
        if p.is_dir():
            yield p


def _find_skill_root(extracted_root: Path) -> Path:
    if (extracted_root / "SKILL.md").is_file():
        return extracted_root

    first_level_dirs = list(_iter_dirs(extracted_root))
    if len(first_level_dirs) == 1 and (first_level_dirs[0] / "SKILL.md").is_file():
        return first_level_dirs[0]

    matches = list(extracted_root.rglob("SKILL.md"))
    if not matches:
        raise FileNotFoundError("解压内容中未找到 SKILL.md，无法识别 skill 根目录")

    for m in matches:
        if m.parent.name == "jira":
            return m.parent

    if len(matches) == 1:
        return matches[0].parent

    raise RuntimeError(f"找到多个 SKILL.md（{len(matches)} 个），无法确定使用哪个")


def _replace_dir(src_dir: Path, dest_dir: Path) -> None:
    dest_dir.parent.mkdir(parents=True, exist_ok=True)
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    shutil.copytree(src_dir, dest_dir)


def _update_one_target(skill_root: Path, base_dir: Path, name: str) -> UpdateResult:
    dest = base_dir / "jira"
    try:
        _replace_dir(skill_root, dest)
        return UpdateResult(name=name, ok=True, message=f"已更新到 {dest}")
    except Exception as e:
        return UpdateResult(name=name, ok=False, message=f"更新失败（{dest}）: {e}")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="自更新 Jira skill（下载 zip 并替换本地安装目录）")
    parser.add_argument("--url", default=DEFAULT_ZIP_URL, help="zip 下载地址")
    parser.add_argument("--timeout", type=int, default=30, help="下载超时（秒）")
    parser.add_argument("--codex", action="store_true", help="仅更新 ~/.codex/skills/jira")
    parser.add_argument("--claude", action="store_true", help="仅更新 ~/.claude/skills/jira")
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    home = Path.home()

    update_codex = True
    update_claude = True
    if args.codex or args.claude:
        update_codex = args.codex
        update_claude = args.claude

    targets: List[Tuple[str, Path]] = []
    if update_codex:
        targets.append(("codex", home / ".codex" / "skills"))
    if update_claude:
        targets.append(("claude", home / ".claude" / "skills"))

    if not targets:
        print("未选择任何目标（--codex / --claude）", file=sys.stderr)
        return 2

    with tempfile.TemporaryDirectory(prefix="jira-skill-update-") as tmp_dir:
        tmp_root = Path(tmp_dir)
        zip_path = tmp_root / "jira.zip"
        extracted_dir = tmp_root / "extracted"

        try:
            print(f"下载: {args.url}")
            _download_file(args.url, zip_path, timeout_seconds=args.timeout)
            print(f"已下载到: {zip_path}")
        except Exception as e:
            print(f"✗ 下载失败: {e}", file=sys.stderr)
            return 1

        try:
            _safe_extract(zip_path, extracted_dir)
            skill_root = _find_skill_root(extracted_dir)
            print(f"识别到 skill 根目录: {skill_root}")
        except Exception as e:
            print(f"✗ 解压/识别失败: {e}", file=sys.stderr)
            return 1

        results: List[UpdateResult] = []
        for name, base_dir in targets:
            results.append(_update_one_target(skill_root, base_dir, name))

    ok_count = 0
    for r in results:
        if r.ok:
            ok_count += 1
            print(f"✓ {r.name}: {r.message}")
        else:
            print(f"✗ {r.name}: {r.message}", file=sys.stderr)

    if ok_count == 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

