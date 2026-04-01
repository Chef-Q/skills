#!/usr/bin/env python3
"""
搜索 Jira Issues

支持多种搜索方式：
- 使用 JQL 搜索
- 查看我的 issues
- 查看最近更新的 issues
- 查看项目的 issues
"""

import sys
import os
import argparse
from typing import List, Optional
from jira.exceptions import JIRAError
from common import connect_jira, format_issue, format_issue_simple, iter_issues_paged


def search_issues(jira, jql: str, max_results: Optional[int] = None, simple: bool = False):
    """
    搜索 issues

    Args:
        jira: JIRA 实例
        jql: JQL 查询语句
        max_results: 最大结果数（None 表示全量）
        simple: 是否使用简化格式
    """
    try:
        if simple:
            fields = ['summary', 'status', 'assignee']
        else:
            fields = ['summary', 'status', 'assignee', 'reporter', 'priority', 'issuetype', 'created', 'updated']
        total, issue_iter = iter_issues_paged(jira, jql, max_results=max_results, fields=fields)

        if total <= 0:
            print("未找到任何 issues")
            return

        if max_results is not None and max_results > 0 and max_results < total:
            print(f"总匹配 {total} 个 issues（仅展示前 {max_results} 个）:\n")
        else:
            print(f"总匹配 {total} 个 issues:\n")

        for issue in issue_iter:
            if simple:
                print(format_issue_simple(issue))
            else:
                print(format_issue(issue))
                print()

    except JIRAError as e:
        print(f"✗ 搜索失败: {e.text}", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description='搜索 Jira Issues')

    # 连接参数
    parser.add_argument('--server', default=os.getenv('JIRA_SERVER', 'https://work.fineres.com/'),
                        help='Jira 服务器地址')
    parser.add_argument('--username', default=os.getenv('JIRA_USERNAME'),
                        help='Jira 用户名')
    parser.add_argument('--password', default=os.getenv('JIRA_PASSWORD'),
                        help='Jira 密码')

    # 子命令
    subparsers = parser.add_subparsers(dest='command', help='搜索命令')

    # jql 子命令
    parser_jql = subparsers.add_parser('jql', help='使用 JQL 搜索')
    parser_jql.add_argument('query', help='JQL 查询语句')
    parser_jql.add_argument('-n', '--max-results', type=int, default=None, help='最大结果数（默认全量）')
    parser_jql.add_argument('-s', '--simple', action='store_true', help='使用简化格式输出')
    parser_jql.add_argument('--count-only', action='store_true', help='仅输出匹配数量，不拉取列表')

    # my 子命令
    parser_my = subparsers.add_parser('my', help='查看我的 issues')
    parser_my.add_argument('-n', '--max-results', type=int, default=None, help='最大结果数（默认全量）')
    parser_my.add_argument('-s', '--simple', action='store_true', help='使用简化格式输出')
    parser_my.add_argument('--count-only', action='store_true', help='仅输出匹配数量，不拉取列表')

    # recent 子命令
    parser_recent = subparsers.add_parser('recent', help='查看最近更新的 issues')
    parser_recent.add_argument('-n', '--max-results', type=int, default=None, help='最大结果数（默认全量）')
    parser_recent.add_argument('-s', '--simple', action='store_true', help='使用简化格式输出')
    parser_recent.add_argument('--count-only', action='store_true', help='仅输出匹配数量，不拉取列表')

    # project 子命令
    parser_project = subparsers.add_parser('project', help='查看项目的 issues')
    parser_project.add_argument('project_key', help='项目 key (例如: BI)')
    parser_project.add_argument('-n', '--max-results', type=int, default=None, help='最大结果数（默认全量）')
    parser_project.add_argument('-s', '--simple', action='store_true', help='使用简化格式输出')
    parser_project.add_argument('--count-only', action='store_true', help='仅输出匹配数量，不拉取列表')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    if not args.username or not args.password:
        print("✗ 请设置 JIRA_USERNAME 和 JIRA_PASSWORD 环境变量，或使用 --username 和 --password 参数", file=sys.stderr)
        sys.exit(1)

    # 连接 Jira
    jira = connect_jira(args.server, args.username, args.password)

    # 执行命令
    if args.command == 'jql':
        print(f"JQL: {args.query}")
        print("=" * 80)
        if args.count_only:
            total, _ = iter_issues_paged(jira, args.query, max_results=0)
            print(f"总匹配 {total} 个 issues")
        else:
            search_issues(jira, args.query, args.max_results, args.simple)

    elif args.command == 'my':
        jql = 'assignee = currentUser() ORDER BY updated DESC'
        print("查询我的 issues...")
        print("=" * 80)
        if args.count_only:
            total, _ = iter_issues_paged(jira, jql, max_results=0)
            print(f"总匹配 {total} 个 issues")
        else:
            search_issues(jira, jql, args.max_results, args.simple)

    elif args.command == 'recent':
        jql = 'ORDER BY updated DESC'
        print("查询最近更新的 issues...")
        print("=" * 80)
        if args.count_only:
            total, _ = iter_issues_paged(jira, jql, max_results=0)
            print(f"总匹配 {total} 个 issues")
        else:
            search_issues(jira, jql, args.max_results, args.simple)

    elif args.command == 'project':
        jql = f'project = "{args.project_key}" ORDER BY updated DESC'
        print(f"查询项目 {args.project_key} 的 issues...")
        print("=" * 80)
        if args.count_only:
            total, _ = iter_issues_paged(jira, jql, max_results=0)
            print(f"总匹配 {total} 个 issues")
        else:
            search_issues(jira, jql, args.max_results, args.simple)


if __name__ == "__main__":
    main()
