#!/usr/bin/env python3
"""
搜索自定义字段

根据关键词搜索 Jira 的自定义字段
"""

import sys
import os
import argparse
from common import connect_jira


def search_fields(jira, keyword: str, custom_only: bool = True):
    """
    搜索包含关键词的字段

    Args:
        jira: JIRA 实例
        keyword: 搜索关键词
        custom_only: 仅搜索自定义字段
    """
    print(f"搜索包含 '{keyword}' 的字段:")
    print("=" * 80)

    fields = jira.fields()

    if custom_only:
        fields = [f for f in fields if f['custom']]

    # 搜索字段名称或 ID 包含关键词的字段
    matching_fields = [
        f for f in fields
        if keyword.lower() in f['name'].lower() or keyword.lower() in f['id'].lower()
    ]

    if not matching_fields:
        print(f"未找到包含 '{keyword}' 的字段")
        return

    print(f"找到 {len(matching_fields)} 个匹配的字段:\n")

    for field in matching_fields:
        print(f"- {field['name']} ({field['id']})")
        if field.get('schema'):
            print(f"  类型: {field['schema'].get('type', 'N/A')}")
        if field.get('custom'):
            print(f"  自定义: 是")
        print()


def main():
    parser = argparse.ArgumentParser(description='搜索自定义字段')

    # 连接参数
    parser.add_argument('--server', default=os.getenv('JIRA_SERVER', 'https://work.fineres.com/'),
                        help='Jira 服务器地址')
    parser.add_argument('--username', default=os.getenv('JIRA_USERNAME'),
                        help='Jira 用户名')
    parser.add_argument('--password', default=os.getenv('JIRA_PASSWORD'),
                        help='Jira 密码')

    # 搜索参数
    parser.add_argument('keyword', help='搜索关键词')
    parser.add_argument('--all', action='store_true', help='搜索所有字段（包括系统字段）')

    args = parser.parse_args()

    if not args.username or not args.password:
        print("✗ 请设置 JIRA_USERNAME 和 JIRA_PASSWORD 环境变量，或使用 --username 和 --password 参数", file=sys.stderr)
        sys.exit(1)

    # 连接 Jira
    jira = connect_jira(args.server, args.username, args.password)

    # 搜索字段
    search_fields(jira, args.keyword, custom_only=not args.all)


if __name__ == "__main__":
    main()
