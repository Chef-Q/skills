#!/usr/bin/env python3
"""
探索 Jira 环境的脚本

用于了解 Jira 实例的项目、字段、issue 类型等信息
"""

import sys
import json
from jira import JIRA
from jira.exceptions import JIRAError


def explore_jira(server: str, username: str, password: str):
    """探索 Jira 环境并输出详细信息"""

    print(f"正在连接到 Jira 服务器: {server}")
    print("=" * 80)

    try:
        # 连接到 Jira
        jira = JIRA(
            server=server,
            basic_auth=(username, password),
            options={'verify': True}
        )

        print("✓ 连接成功!\n")

        # 1. 获取当前用户信息
        print("1. 当前用户信息:")
        print("-" * 80)
        myself = jira.myself()
        print(f"  用户名: {myself.get('name', 'N/A')}")
        print(f"  显示名称: {myself.get('displayName', 'N/A')}")
        print(f"  邮箱: {myself.get('emailAddress', 'N/A')}")
        print(f"  时区: {myself.get('timeZone', 'N/A')}")
        print()

        # 2. 获取所有项目
        print("2. 所有项目列表:")
        print("-" * 80)
        projects = jira.projects()
        print(f"  共 {len(projects)} 个项目:\n")
        for proj in projects[:10]:  # 只显示前10个
            print(f"  [{proj.key}] {proj.name}")
            try:
                project_detail = jira.project(proj.key)
                print(f"      负责人: {project_detail.lead.displayName if hasattr(project_detail, 'lead') else 'N/A'}")
            except:
                pass
        if len(projects) > 10:
            print(f"\n  ... 还有 {len(projects) - 10} 个项目")
        print()

        # 3. 获取 issue 类型
        print("3. Issue 类型:")
        print("-" * 80)
        issue_types = jira.issue_types()
        for itype in issue_types:
            print(f"  - {itype.name} (ID: {itype.id})")
            if hasattr(itype, 'description') and itype.description:
                print(f"    描述: {itype.description}")
        print()

        # 4. 获取优先级
        print("4. 优先级列表:")
        print("-" * 80)
        priorities = jira.priorities()
        for priority in priorities:
            print(f"  - {priority.name} (ID: {priority.id})")
        print()

        # 5. 获取状态
        print("5. 状态列表:")
        print("-" * 80)
        statuses = jira.statuses()
        for status in statuses[:20]:  # 只显示前20个
            print(f"  - {status.name} (ID: {status.id})")
            if hasattr(status, 'description') and status.description:
                print(f"    描述: {status.description}")
        print()

        # 6. 获取所有字段
        print("6. 自定义字段列表:")
        print("-" * 80)
        fields = jira.fields()
        custom_fields = [f for f in fields if f['custom']]
        print(f"  共 {len(custom_fields)} 个自定义字段:\n")
        for field in custom_fields[:20]:  # 只显示前20个
            print(f"  - {field['name']} ({field['id']})")
            if field.get('schema'):
                print(f"    类型: {field['schema'].get('type', 'N/A')}")
        if len(custom_fields) > 20:
            print(f"\n  ... 还有 {len(custom_fields) - 20} 个字段")
        print()

        # 7. 尝试搜索最近的 issues（如果有权限）
        print("7. 最近更新的 Issues（前5个）:")
        print("-" * 80)
        try:
            recent_issues = jira.search_issues(
                'order by updated DESC',
                maxResults=5
            )
            for issue in recent_issues:
                print(f"  [{issue.key}] {issue.fields.summary}")
                print(f"    类型: {issue.fields.issuetype.name}")
                print(f"    状态: {issue.fields.status.name}")
                print(f"    优先级: {issue.fields.priority.name if hasattr(issue.fields, 'priority') and issue.fields.priority else 'N/A'}")
                print(f"    报告人: {issue.fields.reporter.displayName if hasattr(issue.fields, 'reporter') and issue.fields.reporter else 'N/A'}")
                print(f"    经办人: {issue.fields.assignee.displayName if hasattr(issue.fields, 'assignee') and issue.fields.assignee else '未分配'}")
                print()
        except JIRAError as e:
            print(f"  无法搜索 issues: {e}")

        # 8. 如果有项目，获取第一个项目的详细信息
        if projects:
            print(f"8. 示例项目详情（{projects[0].key}）:")
            print("-" * 80)
            try:
                proj_detail = jira.project(projects[0].key)

                # 组件
                components = jira.project_components(projects[0].key)
                if components:
                    print(f"  组件 ({len(components)} 个):")
                    for comp in components[:5]:
                        print(f"    - {comp.name}")
                    if len(components) > 5:
                        print(f"    ... 还有 {len(components) - 5} 个组件")

                # 版本
                versions = jira.project_versions(projects[0].key)
                if versions:
                    print(f"\n  版本 ({len(versions)} 个):")
                    for ver in versions[:5]:
                        print(f"    - {ver.name}")
                    if len(versions) > 5:
                        print(f"    ... 还有 {len(versions) - 5} 个版本")

                # 角色
                roles = jira.project_roles(projects[0].key)
                if roles:
                    print(f"\n  项目角色:")
                    for role_name in list(roles.keys())[:5]:
                        print(f"    - {role_name}")

            except Exception as e:
                print(f"  无法获取项目详情: {e}")

        print("\n" + "=" * 80)
        print("探索完成!")

    except JIRAError as e:
        print(f"\n✗ Jira 错误: {e.status_code} - {e.text}")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ 连接失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    # 从环境变量或参数获取连接信息
    import os

    server = os.getenv('JIRA_SERVER', 'https://work.fineres.com/')
    username = os.getenv('JIRA_USERNAME', 'Anner')
    password = os.getenv('JIRA_PASSWORD', '')

    if len(sys.argv) > 1:
        server = sys.argv[1]
    if len(sys.argv) > 2:
        username = sys.argv[2]
    if len(sys.argv) > 3:
        password = sys.argv[3]

    explore_jira(server, username, password)
