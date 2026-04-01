#!/usr/bin/env python3
"""
Jira 通用工具模块

提供 Jira 连接和常用工具函数
"""

import warnings
warnings.filterwarnings(
    "ignore",
    message=r"urllib3 v2 only supports OpenSSL.*",
    category=Warning,
)

import sys
from jira import JIRA
from jira.exceptions import JIRAError
from typing import Any, Iterator, List, Optional, Sequence, Tuple


def connect_jira(server: str, username: str, password: str) -> JIRA:
    """
    连接到 Jira 服务器

    Args:
        server: Jira 服务器地址
        username: 用户名
        password: 密码

    Returns:
        JIRA 实例

    Raises:
        SystemExit: 连接失败时退出
    """
    try:
        jira = JIRA(
            server=server,
            basic_auth=(username, password),
            options={'verify': True}
        )
        return jira
    except JIRAError as e:
        print(f"✗ Jira 连接失败: {e.status_code} - {e.text}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"✗ 连接失败: {e}", file=sys.stderr)
        sys.exit(1)

def search_issues_paged(
    jira: JIRA,
    jql: str,
    max_results: Optional[int],
    fields: Optional[Sequence[str]] = None,
    page_size: int = 200
) -> Tuple[List[Any], int]:
    """
    分页搜索 issues（避免 Jira 默认分页导致数量不准）

    设计目标：
    - 数量准确：支持拉取超过单页上限（常见 50）时自动翻页
    - 性能可控：只拉取必要字段，且最多拉取 max_results 条
    - 统计友好：返回 total（总匹配数），便于只关心数量的场景

    Args:
        jira: JIRA 实例
        jql: JQL 查询语句
        max_results: 需要拉取的最大条数；<= 0 表示不拉取列表，仅返回 total
        fields: 需要拉取的字段（尽量精简）
        page_size: 单页请求条数（服务端可能会强制更小的上限）

    Returns:
        (issues, total)：
        - issues: 实际拉取到的 issue 列表（长度 <= max_results）
        - total: JQL 匹配的总数量
    """
    if fields is None:
        fields = ['summary', 'status', 'assignee', 'reporter', 'priority', 'issuetype', 'created', 'updated']

    if max_results is None:
        total, iterator = iter_issues_paged(jira, jql, max_results=None, fields=fields, page_size=page_size)
        return list(iterator), total

    if max_results <= 0:
        result = jira.search_issues(jql, maxResults=0, fields='id')
        total = getattr(result, 'total', 0)
        return [], total

    safe_page_size = max(1, min(int(page_size), int(max_results)))
    first_page = jira.search_issues(jql, startAt=0, maxResults=safe_page_size, fields=list(fields))
    total = getattr(first_page, 'total', len(first_page))

    issues: List[Any] = list(first_page)
    start_at = len(issues)

    while len(issues) < max_results and start_at < total:
        remaining = max_results - len(issues)
        page = jira.search_issues(
            jql,
            startAt=start_at,
            maxResults=min(safe_page_size, remaining),
            fields=list(fields)
        )
        if not page:
            break
        issues.extend(list(page))
        start_at += len(page)

    return issues, total


def iter_issues_paged(
    jira: JIRA,
    jql: str,
    max_results: Optional[int] = None,
    fields: Optional[Sequence[str]] = None,
    page_size: int = 200
) -> Tuple[int, Iterator[Any]]:
    """
    分页迭代 issues（优先用于全量场景，避免一次性堆在内存里）

    Args:
        jira: JIRA 实例
        jql: JQL 查询语句
        max_results: 最大返回条数；None 表示全量；0 表示不拉取列表
        fields: 需要拉取的字段（尽量精简）
        page_size: 单页请求条数（服务端可能会强制更小的上限）

    Returns:
        (total, iterator)：total 为总匹配数，iterator 为 issue 的迭代器
    """
    if fields is None:
        fields = ['summary', 'status', 'assignee', 'reporter', 'priority', 'issuetype', 'created', 'updated']

    if max_results == 0:
        result = jira.search_issues(jql, maxResults=0, fields='id')
        total = getattr(result, 'total', 0)
        return total, iter(())

    if max_results is not None and max_results < 0:
        max_results = None

    first_page_size = int(page_size)
    if max_results is not None:
        first_page_size = min(first_page_size, int(max_results))

    first_page_size = max(1, first_page_size)
    first_page = jira.search_issues(jql, startAt=0, maxResults=first_page_size, fields=list(fields))
    total = getattr(first_page, 'total', len(first_page))

    def generator() -> Iterator[Any]:
        yielded = 0
        for issue in first_page:
            yield issue
            yielded += 1
            if max_results is not None and yielded >= max_results:
                return

        start_at = len(first_page)
        while start_at < total and (max_results is None or yielded < max_results):
            remaining = int(page_size)
            if max_results is not None:
                remaining = min(remaining, max_results - yielded)
            remaining = max(1, remaining)

            page = jira.search_issues(jql, startAt=start_at, maxResults=remaining, fields=list(fields))
            if not page:
                return

            for issue in page:
                yield issue
                yielded += 1
                if max_results is not None and yielded >= max_results:
                    return

            start_at += len(page)

    return total, generator()


def format_issue(issue: Any, detailed: bool = False) -> str:
    """
    格式化 issue 输出

    Args:
        issue: Jira issue 对象
        detailed: 是否显示详细信息

    Returns:
        格式化后的字符串
    """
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

    if detailed:
        if hasattr(issue.fields, 'description') and issue.fields.description:
            desc = issue.fields.description[:200]
            output.append(f"  描述: {desc}...")

        if hasattr(issue.fields, 'components') and issue.fields.components:
            output.append(f"  组件: {', '.join([c.name for c in issue.fields.components])}")

        if hasattr(issue.fields, 'labels') and issue.fields.labels:
            output.append(f"  标签: {', '.join(issue.fields.labels)}")

        if hasattr(issue.fields, 'fixVersions') and issue.fields.fixVersions:
            output.append(f"  修复版本: {', '.join([v.name for v in issue.fields.fixVersions])}")

    output.append(f"  链接: {issue.permalink()}")

    return '\n'.join(output)


def format_issue_simple(issue: Any) -> str:
    """
    简化格式输出 issue

    Args:
        issue: Jira issue 对象

    Returns:
        简化格式的字符串
    """
    assignee = issue.fields.assignee.displayName if hasattr(issue.fields, 'assignee') and issue.fields.assignee else '未分配'
    return f"[{issue.key}] {issue.fields.summary} | {issue.fields.status.name} | {assignee}"
