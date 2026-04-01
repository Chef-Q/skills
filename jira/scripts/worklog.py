#!/usr/bin/env python3
"""
记录/查看 Jira 工作日志（Worklog）

支持：
- add：给 issue 添加工作日志
- list：列出 issue 的工作日志

说明：
- 需要 Jira 启用时间追踪/工作日志功能，并且账号具备权限
"""

import sys
import os
import argparse
import re
from datetime import datetime
from datetime import timedelta
from typing import List, Optional, Tuple

from common import connect_jira


def _format_started(dt: datetime) -> str:
    # Jira 常见 started 格式：2026-01-13T10:00:00.000+0800
    dt = dt.astimezone()
    return dt.strftime("%Y-%m-%dT%H:%M:%S.000%z")


def _parse_started(value: Optional[str]) -> str:
    if not value:
        return _format_started(datetime.now().astimezone())

    v = value.strip()
    if not v or v.lower() in {"now", "today"}:
        return _format_started(datetime.now().astimezone())

    # 支持几种常见输入：YYYY-MM-DD / YYYY-MM-DD HH:MM / YYYY-MM-DDTHH:MM / YYYY-MM-DD HH:MM:SS
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            dt = datetime.strptime(v, fmt)
            return _format_started(dt.astimezone())
        except Exception:
            continue

    print("✗ started 格式不支持，请使用：YYYY-MM-DD 或 YYYY-MM-DD HH:MM（或传 now）", file=sys.stderr)
    raise SystemExit(2)

def _parse_started_dt(value: str) -> datetime:
    # value 来自 Jira worklog.started：通常是 2026-01-13T10:00:00.000+0800
    v = (value or "").strip()
    if not v:
        raise ValueError("empty started")
    for fmt in ("%Y-%m-%dT%H:%M:%S.000%z", "%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            return datetime.strptime(v, fmt)
        except Exception:
            continue
    raise ValueError(f"unsupported started: {value}")


def _parse_time_spent_seconds(value: str) -> int:
    """
    解析 Jira timeSpent 常见输入为秒：1h / 30m / 1h 30m / 2d / 1w
    注：不同 Jira 配置下 1d 的小时数可能不同；这里按 8h/天、5天/周估算，仅用于冲突检测。
    """
    s = (value or "").strip().lower()
    if not s:
        return 0
    total = 0
    # 支持 "1h 30m" 或 "1h30m"
    for num, unit in re.findall(r"(\\d+)\\s*([wdhm])", s):
        n = int(num)
        if unit == "m":
            total += n * 60
        elif unit == "h":
            total += n * 3600
        elif unit == "d":
            total += n * 8 * 3600
        elif unit == "w":
            total += n * 5 * 8 * 3600
    return total


def _overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    return max(a_start, b_start) < min(a_end, b_end)


def _today_ymd() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d")


def _filter_today(worklogs: List, ymd: str) -> List:
    out = []
    for wl in worklogs:
        started = getattr(wl, "started", "") or ""
        if started.startswith(ymd):
            out.append(wl)
    return out


def cmd_add(jira, args: argparse.Namespace) -> int:
    issue_key = args.issue_key
    time_spent = args.time
    comment = args.comment or ""
    started = _parse_started(args.started)
    check_overlap = not args.no_check_overlap

    try:
        issue = jira.issue(issue_key)
        if check_overlap:
            existing = jira.worklogs(issue)
            existing = _filter_today(existing, _today_ymd())

            new_start = _parse_started_dt(started)
            seconds = _parse_time_spent_seconds(time_spent)
            if seconds > 0:
                new_end = new_start + timedelta(seconds=seconds)
                myself = jira.myself() or {}
                my_ident = myself.get("accountId") or myself.get("key") or myself.get("name")
                for wl in existing:
                    author = getattr(wl, "author", None)
                    author_ident = getattr(author, "accountId", None) or getattr(author, "key", None) or getattr(author, "name", None)
                    if my_ident and author_ident and author_ident != my_ident:
                        continue
                    old_started = getattr(wl, "started", "") or ""
                    try:
                        old_start = _parse_started_dt(old_started)
                    except Exception:
                        continue
                    old_seconds = getattr(wl, "timeSpentSeconds", None)
                    if not isinstance(old_seconds, int):
                        continue
                    old_end = old_start + timedelta(seconds=old_seconds)
                    if _overlaps(new_start, new_end, old_start, old_end):
                        if args.force:
                            break
                        print("✗ 检测到同 issue 当天 worklog 时间段冲突，建议先 list 确认后调整 started；如需强制请加 --force", file=sys.stderr)
                        print(f"new: {new_start.isoformat()} ~ {new_end.isoformat()}  ({time_spent})", file=sys.stderr)
                        print(f"old: {old_start.isoformat()} ~ {old_end.isoformat()}  ({old_seconds}s)", file=sys.stderr)
                        return 2

        wl = jira.add_worklog(
            issue=issue,
            timeSpent=time_spent,
            comment=comment,
            started=started,
        )
        wid = getattr(wl, "id", None)
        print(f"✓ worklog added: {issue_key} id={wid} time={time_spent} started={started}")
        if comment:
            print(f"comment: {comment}")
        return 0
    except Exception as e:
        print(f"✗ 添加 worklog 失败: {e}", file=sys.stderr)
        return 1


def cmd_list(jira, args: argparse.Namespace) -> int:
    issue_key = args.issue_key
    try:
        issue = jira.issue(issue_key)
        worklogs = jira.worklogs(issue)
    except Exception as e:
        print(f"✗ 获取 worklogs 失败: {e}", file=sys.stderr)
        return 1

    if not worklogs:
        print("暂无 worklog")
        return 0

    if args.today:
        worklogs = _filter_today(worklogs, _today_ymd())
        if not worklogs:
            print("今天暂无 worklog")
            return 0

    # 默认按 started/created 排序（新→旧）
    def _sort_key(w):
        started = getattr(w, "started", "") or ""
        created = getattr(w, "created", "") or ""
        return (started, created)

    worklogs = sorted(worklogs, key=_sort_key, reverse=True)
    if args.max_results and args.max_results > 0:
        worklogs = worklogs[: args.max_results]

    print(f"Issue: {issue_key}")
    print("=" * 80)
    total_seconds = 0
    for wl in worklogs:
        wid = getattr(wl, "id", "")
        author = getattr(getattr(wl, "author", None), "displayName", "Unknown")
        started = getattr(wl, "started", "")
        time_spent = getattr(wl, "timeSpent", "") or getattr(wl, "timeSpentSeconds", "")
        if isinstance(getattr(wl, "timeSpentSeconds", None), int):
            total_seconds += int(getattr(wl, "timeSpentSeconds"))
        comment = getattr(wl, "comment", "") or ""
        comment = str(comment).replace("\n", " ").strip()
        if len(comment) > 160:
            comment = comment[:160] + "..."
        print(f"- id={wid} author={author} started={started} time={time_spent}")
        if comment:
            print(f"  comment: {comment}")
    if args.sum:
        hours = total_seconds / 3600.0
        print("-" * 80)
        print(f"sum: {total_seconds}s ({hours:.2f}h)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Jira Worklog - 记录/查看工作日志")

    parser.add_argument("--server", default=os.getenv("JIRA_SERVER", "https://work.fineres.com/"), help="Jira 服务器地址")
    parser.add_argument("--username", default=os.getenv("JIRA_USERNAME"), help="Jira 用户名")
    parser.add_argument("--password", default=os.getenv("JIRA_PASSWORD"), help="Jira 密码")

    sub = parser.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add", help="添加 worklog")
    p_add.add_argument("issue_key", help="Issue key (例如: BI-12345)")
    p_add.add_argument("-t", "--time", required=True, help='耗时（Jira 格式），例如 "1h" / "30m" / "1h 30m"')
    p_add.add_argument("-c", "--comment", help="备注（可选）")
    p_add.add_argument("--started", help='开始时间（可选）：YYYY-MM-DD / YYYY-MM-DD HH:MM / now')
    p_add.add_argument("--no-check-overlap", action="store_true", help="不检测同 issue 当天时间段冲突")
    p_add.add_argument("--force", action="store_true", help="检测到冲突也强制添加（谨慎）")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="列出 worklogs")
    p_list.add_argument("issue_key", help="Issue key (例如: BI-12345)")
    p_list.add_argument("-n", "--max-results", type=int, default=20, help="最多展示条数（默认 20）")
    p_list.add_argument("--today", action="store_true", help="仅展示今天的 worklog（按 started 日期过滤）")
    p_list.add_argument("--sum", action="store_true", help="展示合计耗时")
    p_list.set_defaults(func=cmd_list)

    args = parser.parse_args()

    if not args.username or not args.password:
        print("✗ 请设置 JIRA_USERNAME 和 JIRA_PASSWORD 环境变量，或使用 --username 和 --password 参数", file=sys.stderr)
        return 1

    jira = connect_jira(args.server, args.username, args.password)
    return int(args.func(jira, args))


if __name__ == "__main__":
    raise SystemExit(main())
