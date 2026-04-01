#!/usr/bin/env python3
"""
查看 Issue 详情

支持：
- 查看单个 issue 的详细信息
- 查看 issue 的评论
- 查看 issue 的变更历史
"""

import sys
import os
import argparse
from common import connect_jira, format_issue


def view_issue(jira, issue_key: str, show_comments: bool = False, show_history: bool = False):
    """
    查看 issue 详情

    Args:
        jira: JIRA 实例
        issue_key: Issue key
        show_comments: 是否显示评论
        show_history: 是否显示变更历史
    """
    try:
        if show_history:
            issue = jira.issue(issue_key, expand="changelog")
        else:
            issue = jira.issue(issue_key)

        print(f"Issue 详情: {issue_key}")
        print("=" * 80)
        print(format_issue(issue, detailed=True))
        print()

        # 显示评论
        if show_comments:
            print("\n评论:")
            print("-" * 80)
            comments = jira.comments(issue)
            if comments:
                for idx, comment in enumerate(comments, 1):
                    author = comment.author.displayName if hasattr(comment, 'author') else 'Unknown'
                    print(f"\n#{idx} {author} - {comment.created}")
                    body = (comment.body or "").strip()
                    if len(body) > 1000:
                        print(f"{body[:1000]}...\n[内容过长已截断，长度={len(body)}]")
                    else:
                        print(body)
            else:
                print("暂无评论")

        # 显示变更历史
        if show_history:
            print("\n\n变更历史:")
            print("-" * 80)
            changelog = issue.changelog
            if hasattr(changelog, 'histories') and changelog.histories:
                histories = changelog.histories[-10:]  # 只显示最近10条
                for history in histories:
                    author = history.author.displayName if hasattr(history, 'author') else 'Unknown'
                    print(f"\n{author} - {history.created}")
                    for item in history.items:
                        print(f"  {item.field}: {item.fromString} → {item.toString}")
            else:
                print("暂无变更历史")

    except Exception as e:
        print(f"✗ 获取 issue 失败: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description='查看 Issue 详情')

    # 连接参数
    parser.add_argument('--server', default=os.getenv('JIRA_SERVER', 'https://work.fineres.com/'),
                        help='Jira 服务器地址')
    parser.add_argument('--username', default=os.getenv('JIRA_USERNAME'),
                        help='Jira 用户名')
    parser.add_argument('--password', default=os.getenv('JIRA_PASSWORD'),
                        help='Jira 密码')

    # Issue 参数
    parser.add_argument('issue_key', help='Issue key (例如: BI-12345)')
    parser.add_argument('-c', '--comments', action='store_true', help='显示评论')
    parser.add_argument('-H', '--history', action='store_true', help='显示变更历史')

    args = parser.parse_args()

    if not args.username or not args.password:
        print("✗ 请设置 JIRA_USERNAME 和 JIRA_PASSWORD 环境变量，或使用 --username 和 --password 参数", file=sys.stderr)
        sys.exit(1)

    # 连接 Jira
    jira = connect_jira(args.server, args.username, args.password)

    # 查看 issue
    view_issue(jira, args.issue_key, args.comments, args.history)


if __name__ == "__main__":
    main()
