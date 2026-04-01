#!/usr/bin/env python3
"""
Jira CLI - 命令行 Jira 查询工具

功能：
- 搜索 issues
- 生成 JQL 语句
- 查看 issue 详情
- 列出项目、字段等信息
"""

import sys
import os
import argparse
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from jira import JIRA
from jira.exceptions import JIRAError
from common import iter_issues_paged, search_issues_paged


class JiraCLI:
    """Jira 命令行工具类"""

    def __init__(self, server: str, username: str, password: str):
        """初始化 Jira 连接"""
        self.last_total: Optional[int] = None
        try:
            self.jira = JIRA(
                server=server,
                basic_auth=(username, password),
                options={'verify': True}
            )
            self.server = server
        except JIRAError as e:
            print(f"✗ Jira 连接失败: {e.status_code} - {e.text}", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"✗ 连接失败: {e}", file=sys.stderr)
            sys.exit(1)

    def search_issues(self, jql: str, max_results: Optional[int] = None, fields: Optional[List[str]] = None) -> List[Any]:
        """搜索 issues"""
        try:
            if fields is None:
                fields = ['summary', 'status', 'assignee', 'reporter', 'priority', 'issuetype', 'created', 'updated']

            issues, total = search_issues_paged(self.jira, jql, max_results, fields=fields)
            self.last_total = total
            return issues
        except JIRAError as e:
            print(f"✗ 搜索失败: {e.text}", file=sys.stderr)
            sys.exit(1)

    def get_issue(self, issue_key: str) -> Any:
        """获取单个 issue 的详情"""
        try:
            return self.jira.issue(issue_key)
        except JIRAError as e:
            print(f"✗ 获取 issue 失败: {e.text}", file=sys.stderr)
            sys.exit(1)

    def get_projects(self) -> List[Any]:
        """获取所有项目"""
        return self.jira.projects()

    def get_myself(self) -> Dict[str, Any]:
        """获取当前用户信息"""
        return self.jira.myself()

    def get_fields(self) -> List[Dict[str, Any]]:
        """获取所有字段"""
        return self.jira.fields()

    def get_issue_types(self) -> List[Any]:
        """获取所有 issue 类型"""
        return self.jira.issue_types()

    def get_priorities(self) -> List[Any]:
        """获取所有优先级"""
        return self.jira.priorities()

    def get_statuses(self) -> List[Any]:
        """获取所有状态"""
        return self.jira.statuses()

    @staticmethod
    def format_issue(issue: Any, detailed: bool = False) -> str:
        """格式化 issue 输出"""
        output = []
        output.append(f"[{issue.key}] {issue.fields.summary}")
        output.append(f"  状态: {issue.fields.status.name}")
        output.append(f"  类型: {issue.fields.issuetype.name}")

        if hasattr(issue.fields, 'priority') and issue.fields.priority:
            output.append(f"  优先级: {issue.fields.priority.name}")

        if hasattr(issue.fields, 'assignee') and issue.fields.assignee:
            output.append(f"  经办人: {issue.fields.assignee.displayName}")
        else:
            output.append(f"  经办人: 未分配")

        if hasattr(issue.fields, 'reporter') and issue.fields.reporter:
            output.append(f"  报告人: {issue.fields.reporter.displayName}")

        if hasattr(issue.fields, 'created'):
            output.append(f"  创建时间: {issue.fields.created}")

        if hasattr(issue.fields, 'updated'):
            output.append(f"  更新时间: {issue.fields.updated}")

        if detailed and hasattr(issue.fields, 'description') and issue.fields.description:
            output.append(f"  描述: {issue.fields.description[:200]}...")

        output.append(f"  链接: {issue.permalink()}")

        return '\n'.join(output)

    @staticmethod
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
        """构建 JQL 查询语句"""
        conditions = []

        if project:
            conditions.append(f'project = "{project}"')

        if assignee:
            if assignee.lower() == 'me' or assignee.lower() == 'currentuser':
                conditions.append('assignee = currentUser()')
            elif assignee.lower() == 'unassigned':
                conditions.append('assignee is EMPTY')
            else:
                conditions.append(f'assignee = "{assignee}"')

        if reporter:
            if reporter.lower() == 'me' or reporter.lower() == 'currentuser':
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

        jql = ' AND '.join(conditions) if conditions else 'order by updated DESC'

        if conditions and order_by:
            jql += f' ORDER BY {order_by}'

        return jql


def cmd_search(cli: JiraCLI, args: argparse.Namespace):
    """执行搜索命令"""
    jql = args.jql
    print(f"JQL: {jql}")
    print("=" * 80)

    fields = ['summary', 'status', 'assignee', 'reporter', 'priority', 'issuetype', 'created', 'updated']
    total, issue_iter = iter_issues_paged(cli.jira, jql, max_results=args.max_results, fields=fields)

    if total <= 0:
        print("未找到任何 issues")
        return

    if args.max_results is not None and args.max_results > 0 and args.max_results < total:
        print(f"总匹配 {total} 个 issues（仅展示前 {args.max_results} 个）:\n")
    else:
        print(f"总匹配 {total} 个 issues:\n")
    for issue in issue_iter:
        print(cli.format_issue(issue))
        print()


def cmd_my_issues(cli: JiraCLI, args: argparse.Namespace):
    """查看我的 issues"""
    jql = 'assignee = currentUser() ORDER BY updated DESC'
    print(f"查询我的 issues...")
    print("=" * 80)

    fields = ['summary', 'status', 'assignee', 'reporter', 'priority', 'issuetype', 'created', 'updated']
    total, issue_iter = iter_issues_paged(cli.jira, jql, max_results=args.max_results, fields=fields)

    if total <= 0:
        print("未找到分配给你的 issues")
        return

    if args.max_results is not None and args.max_results > 0 and args.max_results < total:
        print(f"总匹配 {total} 个分配给你的 issues（仅展示前 {args.max_results} 个）:\n")
    else:
        print(f"总匹配 {total} 个分配给你的 issues:\n")
    for issue in issue_iter:
        print(cli.format_issue(issue))
        print()


def cmd_recent(cli: JiraCLI, args: argparse.Namespace):
    """查看最近更新的 issues"""
    jql = 'ORDER BY updated DESC'
    print(f"查询最近更新的 issues...")
    print("=" * 80)

    fields = ['summary', 'status', 'assignee', 'reporter', 'priority', 'issuetype', 'created', 'updated']
    total, issue_iter = iter_issues_paged(cli.jira, jql, max_results=args.max_results, fields=fields)

    if total <= 0:
        print("未找到任何 issues")
        return

    if args.max_results is not None and args.max_results > 0 and args.max_results < total:
        print(f"总匹配 {total} 个最近更新的 issues（仅展示前 {args.max_results} 个）:\n")
    else:
        print(f"总匹配 {total} 个最近更新的 issues:\n")
    for issue in issue_iter:
        print(cli.format_issue(issue))
        print()


def cmd_project_issues(cli: JiraCLI, args: argparse.Namespace):
    """查看项目的 issues"""
    jql = f'project = "{args.project}" ORDER BY updated DESC'
    print(f"查询项目 {args.project} 的 issues...")
    print("=" * 80)

    fields = ['summary', 'status', 'assignee', 'reporter', 'priority', 'issuetype', 'created', 'updated']
    total, issue_iter = iter_issues_paged(cli.jira, jql, max_results=args.max_results, fields=fields)

    if total <= 0:
        print(f"项目 {args.project} 中未找到任何 issues")
        return

    if args.max_results is not None and args.max_results > 0 and args.max_results < total:
        print(f"总匹配 {total} 个 issues（仅展示前 {args.max_results} 个）:\n")
    else:
        print(f"总匹配 {total} 个 issues:\n")
    for issue in issue_iter:
        print(cli.format_issue(issue))
        print()


def cmd_issue(cli: JiraCLI, args: argparse.Namespace):
    """查看 issue 详情"""
    issue_key = args.issue_key
    print(f"获取 issue {issue_key} 的详情...")
    print("=" * 80)

    issue = cli.get_issue(issue_key)
    print(cli.format_issue(issue, detailed=True))

    # 显示额外信息
    if hasattr(issue.fields, 'components') and issue.fields.components:
        print(f"\n  组件: {', '.join([c.name for c in issue.fields.components])}")

    if hasattr(issue.fields, 'labels') and issue.fields.labels:
        print(f"  标签: {', '.join(issue.fields.labels)}")

    if hasattr(issue.fields, 'fixVersions') and issue.fields.fixVersions:
        print(f"  修复版本: {', '.join([v.name for v in issue.fields.fixVersions])}")


def cmd_projects(cli: JiraCLI, args: argparse.Namespace):
    """列出所有项目"""
    print("所有项目列表:")
    print("=" * 80)

    projects = cli.get_projects()
    print(f"共 {len(projects)} 个项目:\n")

    for proj in projects:
        print(f"[{proj.key}] {proj.name}")
        try:
            project_detail = cli.jira.project(proj.key)
            if hasattr(project_detail, 'lead'):
                print(f"  负责人: {project_detail.lead.displayName}")
        except:
            pass


def cmd_myself(cli: JiraCLI, args: argparse.Namespace):
    """显示当前用户信息"""
    print("当前用户信息:")
    print("=" * 80)

    myself = cli.get_myself()
    print(f"用户名: {myself.get('name', 'N/A')}")
    print(f"显示名称: {myself.get('displayName', 'N/A')}")
    print(f"邮箱: {myself.get('emailAddress', 'N/A')}")
    print(f"时区: {myself.get('timeZone', 'N/A')}")


def cmd_build_jql(cli: JiraCLI, args: argparse.Namespace):
    """构建 JQL 查询语句"""
    jql = JiraCLI.build_jql(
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

    if args.execute:
        print("执行查询...")
        print("=" * 80)
        fields = ['summary', 'status', 'assignee', 'reporter', 'priority', 'issuetype', 'created', 'updated']
        total, issue_iter = iter_issues_paged(cli.jira, jql, max_results=args.max_results, fields=fields)

        if total <= 0:
            print("未找到任何 issues")
            return

        if args.max_results is not None and args.max_results > 0 and args.max_results < total:
            print(f"总匹配 {total} 个 issues（仅展示前 {args.max_results} 个）:\n")
        else:
            print(f"总匹配 {total} 个 issues:\n")

        for issue in issue_iter:
            print(cli.format_issue(issue))
            print()


def cmd_fields(cli: JiraCLI, args: argparse.Namespace):
    """列出所有字段"""
    print("所有字段列表:")
    print("=" * 80)

    fields = cli.get_fields()

    if args.custom_only:
        fields = [f for f in fields if f['custom']]
        print(f"共 {len(fields)} 个自定义字段:\n")
    else:
        print(f"共 {len(fields)} 个字段:\n")

    for field in fields[:args.max_results]:
        print(f"- {field['name']} ({field['id']})")
        if field.get('schema'):
            print(f"  类型: {field['schema'].get('type', 'N/A')}")
        if field.get('custom'):
            print(f"  自定义字段: 是")


def cmd_issue_types(cli: JiraCLI, args: argparse.Namespace):
    """列出所有 issue 类型"""
    print("所有 Issue 类型:")
    print("=" * 80)

    issue_types = cli.get_issue_types()
    print(f"共 {len(issue_types)} 个类型:\n")

    for itype in issue_types:
        print(f"- {itype.name} (ID: {itype.id})")
        if hasattr(itype, 'description') and itype.description:
            print(f"  描述: {itype.description}")


def cmd_priorities(cli: JiraCLI, args: argparse.Namespace):
    """列出所有优先级"""
    print("所有优先级:")
    print("=" * 80)

    priorities = cli.get_priorities()
    print(f"共 {len(priorities)} 个优先级:\n")

    for priority in priorities:
        print(f"- {priority.name} (ID: {priority.id})")


def cmd_statuses(cli: JiraCLI, args: argparse.Namespace):
    """列出所有状态"""
    print("所有状态:")
    print("=" * 80)

    statuses = cli.get_statuses()
    print(f"共 {len(statuses)} 个状态:\n")

    for status in statuses[:args.max_results]:
        print(f"- {status.name} (ID: {status.id})")
        if hasattr(status, 'description') and status.description:
            print(f"  描述: {status.description}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='Jira CLI - 命令行 Jira 查询工具',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    # 全局参数
    parser.add_argument('--server', default=os.getenv('JIRA_SERVER', 'https://work.fineres.com/'),
                        help='Jira 服务器地址')
    parser.add_argument('--username', default=os.getenv('JIRA_USERNAME', 'Anner'),
                        help='Jira 用户名')
    parser.add_argument('--password', default=os.getenv('JIRA_PASSWORD', 'Anner_login_123@FR123'),
                        help='Jira 密码')

    subparsers = parser.add_subparsers(dest='command', help='可用命令')

    # search 命令
    parser_search = subparsers.add_parser('search', help='使用 JQL 搜索 issues')
    parser_search.add_argument('jql', help='JQL 查询语句')
    parser_search.add_argument('-n', '--max-results', type=int, default=None, help='最大结果数（默认全量）')
    parser_search.set_defaults(func=cmd_search)

    # my-issues 命令
    parser_my = subparsers.add_parser('my-issues', help='查看我的 issues')
    parser_my.add_argument('-n', '--max-results', type=int, default=None, help='最大结果数（默认全量）')
    parser_my.set_defaults(func=cmd_my_issues)

    # recent 命令
    parser_recent = subparsers.add_parser('recent', help='查看最近更新的 issues')
    parser_recent.add_argument('-n', '--max-results', type=int, default=None, help='最大结果数（默认全量）')
    parser_recent.set_defaults(func=cmd_recent)

    # project-issues 命令
    parser_proj = subparsers.add_parser('project-issues', help='查看项目的 issues')
    parser_proj.add_argument('project', help='项目 key')
    parser_proj.add_argument('-n', '--max-results', type=int, default=None, help='最大结果数（默认全量）')
    parser_proj.set_defaults(func=cmd_project_issues)

    # issue 命令
    parser_issue = subparsers.add_parser('issue', help='查看 issue 详情')
    parser_issue.add_argument('issue_key', help='Issue key (例如: BI-12345)')
    parser_issue.set_defaults(func=cmd_issue)

    # projects 命令
    parser_projects = subparsers.add_parser('projects', help='列出所有项目')
    parser_projects.set_defaults(func=cmd_projects)

    # myself 命令
    parser_myself = subparsers.add_parser('myself', help='显示当前用户信息')
    parser_myself.set_defaults(func=cmd_myself)

    # build-jql 命令
    parser_jql = subparsers.add_parser('build-jql', help='构建 JQL 查询语句')
    parser_jql.add_argument('-p', '--project', help='项目 key')
    parser_jql.add_argument('-a', '--assignee', help='经办人 (me/currentUser/unassigned/用户名)')
    parser_jql.add_argument('-r', '--reporter', help='报告人 (me/currentUser/用户名)')
    parser_jql.add_argument('-s', '--status', help='状态')
    parser_jql.add_argument('-t', '--type', help='Issue 类型')
    parser_jql.add_argument('--priority', help='优先级')
    parser_jql.add_argument('--text', help='全文搜索')
    parser_jql.add_argument('--created-after', help='创建时间晚于 (YYYY-MM-DD)')
    parser_jql.add_argument('--updated-after', help='更新时间晚于 (YYYY-MM-DD)')
    parser_jql.add_argument('--order-by', default='updated DESC', help='排序方式')
    parser_jql.add_argument('-e', '--execute', action='store_true', help='立即执行查询')
    parser_jql.add_argument('-n', '--max-results', type=int, default=None, help='最大结果数（默认全量）')
    parser_jql.set_defaults(func=cmd_build_jql)

    # fields 命令
    parser_fields = subparsers.add_parser('fields', help='列出所有字段')
    parser_fields.add_argument('--custom-only', action='store_true', help='仅显示自定义字段')
    parser_fields.add_argument('-n', '--max-results', type=int, default=50, help='最大结果数')
    parser_fields.set_defaults(func=cmd_fields)

    # issue-types 命令
    parser_types = subparsers.add_parser('issue-types', help='列出所有 issue 类型')
    parser_types.set_defaults(func=cmd_issue_types)

    # priorities 命令
    parser_priorities = subparsers.add_parser('priorities', help='列出所有优先级')
    parser_priorities.set_defaults(func=cmd_priorities)

    # statuses 命令
    parser_statuses = subparsers.add_parser('statuses', help='列出所有状态')
    parser_statuses.add_argument('-n', '--max-results', type=int, default=50, help='最大结果数')
    parser_statuses.set_defaults(func=cmd_statuses)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # 创建 CLI 实例
    cli = JiraCLI(args.server, args.username, args.password)

    # 执行命令
    args.func(cli, args)


if __name__ == "__main__":
    main()
