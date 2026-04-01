#!/usr/bin/env python3
"""
查看 Jira 信息

支持：
- 查看所有项目
- 查看当前用户信息
- 查看所有字段
- 查看 issue 类型
- 查看优先级
- 查看状态
"""

import sys
import os
import argparse
from common import connect_jira


def list_projects(jira, max_results: int = None):
    """列出所有项目"""
    print("所有项目列表:")
    print("=" * 80)

    projects = jira.projects()
    print(f"共 {len(projects)} 个项目:\n")

    display_count = min(len(projects), max_results) if max_results else len(projects)

    for proj in projects[:display_count]:
        print(f"[{proj.key}] {proj.name}")
        try:
            project_detail = jira.project(proj.key)
            if hasattr(project_detail, 'lead'):
                print(f"  负责人: {project_detail.lead.displayName}")
        except:
            pass

    if max_results and len(projects) > max_results:
        print(f"\n... 还有 {len(projects) - max_results} 个项目")


def show_myself(jira):
    """显示当前用户信息"""
    print("当前用户信息:")
    print("=" * 80)

    myself = jira.myself()
    print(f"用户名: {myself.get('name', 'N/A')}")
    print(f"显示名称: {myself.get('displayName', 'N/A')}")
    print(f"邮箱: {myself.get('emailAddress', 'N/A')}")
    print(f"时区: {myself.get('timeZone', 'N/A')}")


def list_fields(jira, custom_only: bool = False, max_results: int = 50):
    """列出所有字段"""
    print("所有字段列表:")
    print("=" * 80)

    fields = jira.fields()

    if custom_only:
        fields = [f for f in fields if f['custom']]
        print(f"共 {len(fields)} 个自定义字段:\n")
    else:
        print(f"共 {len(fields)} 个字段:\n")

    for field in fields[:max_results]:
        print(f"- {field['name']} ({field['id']})")
        if field.get('schema'):
            print(f"  类型: {field['schema'].get('type', 'N/A')}")
        if field.get('custom'):
            print(f"  自定义: 是")

    if len(fields) > max_results:
        print(f"\n... 还有 {len(fields) - max_results} 个字段")


def list_issue_types(jira):
    """列出所有 issue 类型"""
    print("所有 Issue 类型:")
    print("=" * 80)

    issue_types = jira.issue_types()
    print(f"共 {len(issue_types)} 个类型:\n")

    for itype in issue_types:
        print(f"- {itype.name} (ID: {itype.id})")
        if hasattr(itype, 'description') and itype.description:
            print(f"  描述: {itype.description}")


def list_priorities(jira):
    """列出所有优先级"""
    print("所有优先级:")
    print("=" * 80)

    priorities = jira.priorities()
    print(f"共 {len(priorities)} 个优先级:\n")

    for priority in priorities:
        print(f"- {priority.name} (ID: {priority.id})")


def list_statuses(jira, max_results: int = 50):
    """列出所有状态"""
    print("所有状态:")
    print("=" * 80)

    statuses = jira.statuses()
    print(f"共 {len(statuses)} 个状态:\n")

    for status in statuses[:max_results]:
        print(f"- {status.name} (ID: {status.id})")
        if hasattr(status, 'description') and status.description:
            print(f"  描述: {status.description}")

    if len(statuses) > max_results:
        print(f"\n... 还有 {len(statuses) - max_results} 个状态")


def main():
    parser = argparse.ArgumentParser(description='查看 Jira 信息')

    # 连接参数
    parser.add_argument('--server', default=os.getenv('JIRA_SERVER', 'https://work.fineres.com/'),
                        help='Jira 服务器地址')
    parser.add_argument('--username', default=os.getenv('JIRA_USERNAME'),
                        help='Jira 用户名')
    parser.add_argument('--password', default=os.getenv('JIRA_PASSWORD'),
                        help='Jira 密码')

    # 子命令
    subparsers = parser.add_subparsers(dest='command', help='信息命令')

    # projects 子命令
    parser_projects = subparsers.add_parser('projects', help='列出所有项目')
    parser_projects.add_argument('-n', '--max-results', type=int, help='最大显示数量')

    # myself 子命令
    parser_myself = subparsers.add_parser('myself', help='显示当前用户信息')

    # fields 子命令
    parser_fields = subparsers.add_parser('fields', help='列出所有字段')
    parser_fields.add_argument('--custom-only', action='store_true', help='仅显示自定义字段')
    parser_fields.add_argument('-n', '--max-results', type=int, default=50, help='最大显示数量')

    # issue-types 子命令
    parser_types = subparsers.add_parser('issue-types', help='列出所有 issue 类型')

    # priorities 子命令
    parser_priorities = subparsers.add_parser('priorities', help='列出所有优先级')

    # statuses 子命令
    parser_statuses = subparsers.add_parser('statuses', help='列出所有状态')
    parser_statuses.add_argument('-n', '--max-results', type=int, default=50, help='最大显示数量')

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
    if args.command == 'projects':
        list_projects(jira, args.max_results)
    elif args.command == 'myself':
        show_myself(jira)
    elif args.command == 'fields':
        list_fields(jira, args.custom_only, args.max_results)
    elif args.command == 'issue-types':
        list_issue_types(jira)
    elif args.command == 'priorities':
        list_priorities(jira)
    elif args.command == 'statuses':
        list_statuses(jira, args.max_results)


if __name__ == "__main__":
    main()
