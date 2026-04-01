#!/usr/bin/env python3
"""
按算子分组构建 Jira 知识库文档。

输入：一批 issue key
输出：Markdown 文档，按算子分组，每个算子下列出问题场景和解决方案
"""

import os
import sys
import argparse
from collections import defaultdict
from typing import Dict, List, Any

from common import connect_jira
from extract_operator_kb import build_record


def render_markdown(records: List[Dict[str, Any]]) -> str:
    grouped = defaultdict(list)
    no_operator = []

    for record in records:
        operators = record.get("related_operators") or []
        if not operators:
            no_operator.append(record)
            continue
        for operator in operators:
            grouped[operator].append(record)

    lines: List[str] = []
    lines.append("# Jira 算子案例知识库")
    lines.append("")

    for operator in sorted(grouped.keys()):
        lines.append(f"## {operator}")
        lines.append("")
        for idx, record in enumerate(grouped[operator], 1):
            lines.append(f"### {idx}. {record.get('issue_key', '')}")
            title = record.get("title") or ""
            if title:
                lines.append(f"- 标题：{title}")
            system_tags = record.get("system_tags") or []
            if system_tags:
                lines.append(f"- 系统标签：{' / '.join(system_tags)}")
            lines.append("- 问题场景：")
            scenarios = record.get("problem_scenarios") or []
            if scenarios:
                for item in scenarios:
                    lines.append(f"  - {item}")
            else:
                lines.append("  - 未识别")
            lines.append("- 解决方案：")
            solutions = record.get("solutions") or []
            if solutions:
                for item in solutions:
                    lines.append(f"  - {item}")
            else:
                lines.append("  - 未识别")
            lines.append(f"- 来源：{record.get('issue_key', '')}")
            lines.append("")

    if no_operator:
        lines.append("## 未识别算子")
        lines.append("")
        for idx, record in enumerate(no_operator, 1):
            lines.append(f"### {idx}. {record.get('issue_key', '')}")
            title = record.get("title") or ""
            if title:
                lines.append(f"- 标题：{title}")
            system_tags = record.get("system_tags") or []
            if system_tags:
                lines.append(f"- 系统标签：{' / '.join(system_tags)}")
            lines.append("- 问题场景：")
            scenarios = record.get("problem_scenarios") or []
            if scenarios:
                for item in scenarios:
                    lines.append(f"  - {item}")
            else:
                lines.append("  - 未识别")
            lines.append("- 解决方案：")
            solutions = record.get("solutions") or []
            if solutions:
                for item in solutions:
                    lines.append(f"  - {item}")
            else:
                lines.append("  - 未识别")
            lines.append(f"- 来源：{record.get('issue_key', '')}")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="按算子分组构建 Jira 知识库文档")
    parser.add_argument("issue_keys", nargs="+", help="一个或多个 Issue key")
    parser.add_argument("--server", default=os.getenv("JIRA_SERVER", "https://work.fineres.com/"), help="Jira 服务器地址")
    parser.add_argument("--username", default=os.getenv("JIRA_USERNAME"), help="Jira 用户名")
    parser.add_argument("--password", default=os.getenv("JIRA_PASSWORD"), help="Jira 密码")
    parser.add_argument("--out", help="输出 Markdown 文件路径")
    args = parser.parse_args()

    if not args.username or not args.password:
        print("✗ 请设置 JIRA_USERNAME 和 JIRA_PASSWORD，或用 --username / --password 传入", file=sys.stderr)
        return 1

    jira = connect_jira(args.server, args.username, args.password)
    records = []
    for issue_key in args.issue_keys:
        issue = jira.issue(issue_key)
        records.append(build_record(issue_key, issue, jira))

    markdown = render_markdown(records)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(markdown)
        print(args.out)
    else:
        print(markdown)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
