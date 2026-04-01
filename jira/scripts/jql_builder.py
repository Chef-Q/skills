#!/usr/bin/env python3
"""
JQL 查询构建器

帮助用户快速构建 JQL 查询语句
"""

import sys
import os
import argparse
from typing import Optional
from common import connect_jira, format_issue, format_issue_simple, iter_issues_paged


def build_jql(
    project: Optional[str] = None,
    assignee: Optional[str] = None,
    reporter: Optional[str] = None,
    status: Optional[str] = None,
    issue_type: Optional[str] = None,
    priority: Optional[str] = None,
    text: Optional[str] = None,
    created_after: Optional[str] = None,
    updated_after: Optional[str] = None,
    order_by: str = "updated DESC"
) -> str:
    """
    构建 JQL 查询语句

    Args:
        project: 项目 key
        assignee: 经办人 (me/currentUser/unassigned/用户名)
        reporter: 报告人 (me/currentUser/用户名)
        status: 状态
        issue_type: Issue 类型
        priority: 优先级
        text: 全文搜索
        created_after: 创建时间晚于 (YYYY-MM-DD)
        updated_after: 更新时间晚于 (YYYY-MM-DD)
        order_by: 排序方式

    Returns:
        JQL 查询语句
    """
    conditions = []

    if project:
        conditions.append(f'project = "{project}"')

    if assignee:
        if assignee.lower() in ['me', 'currentuser']:
            conditions.append('assignee = currentUser()')
        elif assignee.lower() == 'unassigned':
            conditions.append('assignee is EMPTY')
        else:
            conditions.append(f'assignee = "{assignee}"')

    if reporter:
        if reporter.lower() in ['me', 'currentuser']:
            conditions.append('reporter = currentUser()')
        else:
            conditions.append(f'reporter = "{reporter}"')

    if status:
        conditions.append(f'status = "{status}"')

    if issue_type:
        conditions.append(f'issuetype = "{issue_type}"')

    if priority:
        conditions.append(f'priority = "{priority}"')

    if text:
        conditions.append(f'text ~ "{text}"')

    if created_after:
        conditions.append(f'created >= "{created_after}"')

    if updated_after:
        conditions.append(f'updated >= "{updated_after}"')

    jql = ' AND '.join(conditions) if conditions else ''

    if order_by:
        if jql:
            jql += f' ORDER BY {order_by}'
        else:
            jql = f'ORDER BY {order_by}'

    return jql


def main():
    parser = argparse.ArgumentParser(
        description='JQL 查询构建器',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  # 查看我负责的 BI 项目的 Bug
  python jql_builder.py -p BI -a me -t Bug

  # 查看最近 7 天更新的紧急问题
  python jql_builder.py --priority 紧急 --updated-after 2026-01-02 -e

  # 查看未分配的任务
  python jql_builder.py -a unassigned -t 任务 --execute
        '''
    )

    # 连接参数
    parser.add_argument('--server', default=os.getenv('JIRA_SERVER', 'https://work.fineres.com/'),
                        help='Jira 服务器地址')
    parser.add_argument('--username', default=os.getenv('JIRA_USERNAME'),
                        help='Jira 用户名')
    parser.add_argument('--password', default=os.getenv('JIRA_PASSWORD'),
                        help='Jira 密码')

    # JQL 构建参数
    parser.add_argument('-p', '--project', help='项目 key')
    parser.add_argument('-a', '--assignee', help='经办人 (me/currentUser/unassigned/用户名)')
    parser.add_argument('-r', '--reporter', help='报告人 (me/currentUser/用户名)')
    parser.add_argument('-s', '--status', help='状态')
    parser.add_argument('-t', '--type', help='Issue 类型')
    parser.add_argument('--priority', help='优先级')
    parser.add_argument('--text', help='全文搜索')
    parser.add_argument('--created-after', help='创建时间晚于 (YYYY-MM-DD)')
    parser.add_argument('--updated-after', help='更新时间晚于 (YYYY-MM-DD)')
    parser.add_argument('--order-by', default='updated DESC', help='排序方式')

    # 执行参数
    parser.add_argument('-e', '--execute', action='store_true', help='立即执行查询')
    parser.add_argument('-n', '--max-results', type=int, default=None, help='最大结果数（默认全量）')
    parser.add_argument('--simple', action='store_true', help='使用简化格式输出')
    parser.add_argument('--count-only', action='store_true', help='仅输出匹配数量，不拉取列表')

    args = parser.parse_args()

    # 构建 JQL
    jql = build_jql(
        project=args.project,
        assignee=args.assignee,
        reporter=args.reporter,
        status=args.status,
        issue_type=args.type,
        priority=args.priority,
        text=args.text,
        created_after=args.created_after,
        updated_after=args.updated_after,
        order_by=args.order_by
    )

    print("生成的 JQL 语句:")
    print("=" * 80)
    print(jql)
    print()

    # 如果需要执行查询
    if args.execute:
        if not args.username or not args.password:
            print("✗ 请设置 JIRA_USERNAME 和 JIRA_PASSWORD 环境变量，或使用 --username 和 --password 参数", file=sys.stderr)
            sys.exit(1)

        print("执行查询...")
        print("=" * 80)

        jira = connect_jira(args.server, args.username, args.password)

        try:
            if args.simple:
                fields = ['summary', 'status', 'assignee']
            else:
                fields = ['summary', 'status', 'assignee', 'reporter', 'priority', 'issuetype', 'created', 'updated']
            if args.count_only:
                total, _ = iter_issues_paged(jira, jql, max_results=0, fields=fields)
                print(f"总匹配 {total} 个 issues")
                return

            total, issue_iter = iter_issues_paged(jira, jql, max_results=args.max_results, fields=fields)

            if total <= 0:
                print("未找到任何 issues")
                return

            if args.max_results is not None and args.max_results > 0 and args.max_results < total:
                print(f"总匹配 {total} 个 issues（仅展示前 {args.max_results} 个）:\n")
            else:
                print(f"总匹配 {total} 个 issues:\n")

            for issue in issue_iter:
                if args.simple:
                    print(format_issue_simple(issue))
                else:
                    print(format_issue(issue))
                    print()

        except Exception as e:
            print(f"✗ 查询失败: {e}", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
