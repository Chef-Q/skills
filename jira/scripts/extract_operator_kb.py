#!/usr/bin/env python3
"""
从 Jira issue 中抽取最小知识库条目：
- 相关算子
- 问题场景
- 解决方案

用法示例：
python scripts/extract_operator_kb.py BI-194318 --username Cane.Qin --password qy.031021
python scripts/extract_operator_kb.py BI-194318 SLA-348810 --format json
"""

import os
import re
import sys
import json
import argparse
from typing import List, Dict, Any, Tuple

from common import connect_jira

OPERATOR_RE = re.compile(r"\b[A-Z][A-Za-z0-9]+(?:Operator|Node)\b")
LOWER_OPERATOR_HINTS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"table\s*scan|tablescan", re.I), "TableScanOperator"),
    (re.compile(r"groupingsets|groupsets", re.I), "TopDownHashGroupingSetsAggregatorOperator"),
    (re.compile(r"window", re.I), "WindowBINode"),
]

SYSTEM_TAG_HINTS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"执行队列|执行线程池|stage放入执行队列|polars计算排队|计算排队", re.I), "执行队列排队"),
    (re.compile(r"cpu超分配|资源不足|计算资源瓶颈|xmx只有\d+g|至少需要\d+g内存支撑", re.I), "资源瓶颈"),
    (re.compile(r"etl更新任务|批量更新任务|读写分离", re.I), "读写资源争抢"),
]
SENTENCE_SPLIT_RE = re.compile(r"[\n。！？；;]+")

SCENARIO_KEYWORDS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"GroupingSets|groupsets", re.I), "走了GroupingSets聚合策略"),
    (re.compile(r"Window|agg\s*\+\s*win", re.I), "存在Window相关计算策略候选"),
    (re.compile(r"超内存|内存不足|OOM|Memory insufficient", re.I), "计算过程中因内存不足导致内存超限"),
    (re.compile(r"耗时长|执行慢|超时", re.I), "执行耗时较长"),
    (re.compile(r"执行队列|执行线程池|stage放入执行队列|start_time 时间很长|start_time上|等待stage", re.I), "执行计划优化后进入执行队列前排队时间较长"),
    (re.compile(r"cpu超分配|资源不足|计算资源瓶颈|排队", re.I), "环境资源不足导致查询任务排队"),
    (re.compile(r"etl更新任务|批量更新任务|读写分离", re.I), "查询与更新任务存在资源争抢"),
]

SCENARIO_SENTENCE_PATTERNS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"主要耗时.*table\s*scan|主要耗时.*全表扫描|全表扫描.*耗时", re.I), "metric 日志显示主要耗时集中在全表扫描 tableScan"),
    (re.compile(r"打开.*耗时|预览.*耗时|查询.*耗时", re.I), "报表或查询执行耗时较长"),
    (re.compile(r"超内存|内存不足|OOM|Memory insufficient", re.I), "计算过程中因内存不足导致内存超限"),
    (re.compile(r"执行计划优化结束.*等待stage放入执行队列|执行线程池排队|执行队列", re.I), "执行计划优化后，任务在进入执行线程池前排队时间较长"),
    (re.compile(r"阻塞期间有etl更新任务|批量更新任务干扰|查询就不会被批量更新任务干扰", re.I), "问题时段存在 ETL 或批量更新任务，查询与更新任务互相争抢资源"),
    (re.compile(r"cpu超分配|资源不足导致.*排队|计算资源瓶颈", re.I), "环境资源不足导致查询执行排队"),
]

SOLUTION_PATTERNS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"调大内存|增大内存|加大内存", re.I), "适当调大内存"),
    (re.compile(r"更适合走\s*Window|走\s*Window\s*策略|改成\s*Window|适合走\s*Window", re.I), "检查上层业务，判断是否更适合走Window策略"),
    (re.compile(r"规避.*GroupingSets|避免.*GroupingSets|不要走.*GroupingSets", re.I), "评估是否规避GroupingSets聚合策略"),
    (re.compile(r"减少.*分组|减少.*聚合|减少.*维度|减少.*指标", re.I), "减少高开销聚合中的分组、维度或指标数量"),
    (re.compile(r"业务优化|需要业务优化|从业务侧优化", re.I), "优先从业务侧优化，减少触发高开销执行路径的场景"),
    (re.compile(r"维度表字段|字段设计|字段方向", re.I), "检查字段设计，避免不合理的维度字段配置导致额外开销"),
    (re.compile(r"全表扫描|table\s*scan|tablescan", re.I), "评估是否避免高成本全表扫描路径"),
    (re.compile(r"增加cpu资源配置|调整cpu数量|增加cpu资源|扩充cpu资源", re.I), "增加 CPU 资源配置"),
    (re.compile(r"读写分离|扩充资源配读写分离", re.I), "必要时扩容并做读写分离，避免查询任务受更新任务干扰"),
    (re.compile(r"资源不足导致.*排队|计算资源瓶颈|执行队列", re.I), "优先排查资源瓶颈，缓解执行队列排队问题"),
]

REUSABLE_HINTS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"GroupingSets|groupsets", re.I), "评估是否规避GroupingSets聚合策略"),
    (re.compile(r"Window|agg\s*\+\s*win", re.I), "检查上层业务，判断是否更适合走Window策略"),
    (re.compile(r"超内存|内存不足|OOM|Memory insufficient", re.I), "适当调大内存"),
    (re.compile(r"cpu超分配|资源不足|计算资源瓶颈", re.I), "增加 CPU 资源配置"),
    (re.compile(r"读写分离|etl更新任务|批量更新任务", re.I), "必要时扩容并做读写分离，避免查询任务受更新任务干扰"),
]


def normalize_text(text: str) -> str:
    if not text:
        return ""
    return text.replace("\r\n", "\n").replace("\xa0", " ")


def split_sentences(text: str) -> List[str]:
    chunks = [x.strip() for x in SENTENCE_SPLIT_RE.split(normalize_text(text))]
    return [x for x in chunks if x]


def collect_issue_parts(issue, jira) -> Dict[str, Any]:
    summary = getattr(issue.fields, "summary", "") or ""
    description = getattr(issue.fields, "description", "") or ""

    try:
        comments = jira.comments(issue)
    except Exception:
        comments = []

    comment_bodies = []
    for comment in comments:
        body = getattr(comment, "body", "") or ""
        comment_bodies.append(body)

    full_text = normalize_text("\n".join([summary, description] + comment_bodies))
    return {
        "summary": summary,
        "description": description,
        "comments": comment_bodies,
        "full_text": full_text,
    }


def unique_keep_order(items: List[str]) -> List[str]:
    seen = set()
    out = []
    for item in items:
        if not item:
            continue
        if item in seen:
            continue
        seen.add(item)
        out.append(item)
    return out


def extract_operators(text: str) -> List[str]:
    hits = OPERATOR_RE.findall(text)
    for pattern, label in LOWER_OPERATOR_HINTS:
        if pattern.search(text):
            hits.append(label)
    return unique_keep_order(hits)


def extract_system_tags(text: str) -> List[str]:
    hits = []
    for pattern, label in SYSTEM_TAG_HINTS:
        if pattern.search(text):
            hits.append(label)
    return unique_keep_order(hits)


def extract_scenario_labels(text: str) -> List[str]:
    hits = []
    for pattern, label in SCENARIO_KEYWORDS:
        if pattern.search(text):
            hits.append(label)
    return unique_keep_order(hits)


def extract_scenario_sentences(parts: Dict[str, Any]) -> List[str]:
    hits = []
    for text in [parts["summary"], parts["description"]] + parts["comments"]:
        for sentence in split_sentences(text):
            for pattern, label in SCENARIO_SENTENCE_PATTERNS:
                if pattern.search(sentence):
                    hits.append(label)
    return unique_keep_order(hits)


def merge_scenarios(labels: List[str], sentence_hits: List[str]) -> List[str]:
    has_groupingsets = "走了GroupingSets聚合策略" in labels
    has_window = "存在Window相关计算策略候选" in labels
    has_memory = "计算过程中因内存不足导致内存超限" in labels
    has_latency = "执行耗时较长" in labels

    merged = []
    if has_groupingsets and has_memory:
        merged.append("走了GroupingSets聚合策略，计算过程中因内存不足导致内存超限")
    else:
        if has_groupingsets:
            merged.append("走了GroupingSets聚合策略")
        if has_memory:
            merged.append("计算过程中因内存不足导致内存超限")

    for item in sentence_hits:
        merged.append(item)

    if has_latency and not any("耗时" in x for x in merged):
        merged.append("执行耗时较长")

    if has_window and not any("Window" in x for x in merged):
        merged.append("存在Window相关计算策略候选")

    return unique_keep_order(merged)


def extract_solutions(parts: Dict[str, Any]) -> List[str]:
    hits = []

    for text in [parts["description"]] + parts["comments"]:
        for sentence in split_sentences(text):
            for pattern, label in SOLUTION_PATTERNS:
                if pattern.search(sentence):
                    hits.append(label)

    if not hits:
        text = parts["full_text"]
        for pattern, label in SOLUTION_PATTERNS:
            if pattern.search(text):
                hits.append(label)

    if not hits:
        text = parts["full_text"]
        for pattern, label in REUSABLE_HINTS:
            if pattern.search(text):
                hits.append(label)

    return unique_keep_order(hits)


def build_record(issue_key: str, issue, jira) -> Dict[str, Any]:
    parts = collect_issue_parts(issue, jira)
    operators = extract_operators(parts["full_text"])
    system_tags = extract_system_tags(parts["full_text"])
    scenario_labels = extract_scenario_labels(parts["full_text"])
    scenario_sentence_hits = extract_scenario_sentences(parts)
    scenarios = merge_scenarios(scenario_labels, scenario_sentence_hits)
    solutions = extract_solutions(parts)

    return {
        "issue_key": issue_key,
        "title": getattr(issue.fields, "summary", "") or "",
        "related_operators": operators,
        "system_tags": system_tags,
        "problem_scenarios": scenarios,
        "solutions": solutions,
    }


def print_text(record: Dict[str, Any]) -> None:
    print(f"Issue: {record['issue_key']}")
    print(f"标题: {record['title']}")
    print("相关算子:")
    if record["related_operators"]:
        for item in record["related_operators"]:
            print(f"- {item}")
    else:
        print("- 未识别")

    print("系统标签:")
    if record.get("system_tags"):
        for item in record["system_tags"]:
            print(f"- {item}")
    else:
        print("- 未识别")

    print("问题场景:")
    if record["problem_scenarios"]:
        for item in record["problem_scenarios"]:
            print(f"- {item}")
    else:
        print("- 未识别")

    print("解决方案:")
    if record["solutions"]:
        for item in record["solutions"]:
            print(f"- {item}")
    else:
        print("- 未识别")


def main() -> int:
    parser = argparse.ArgumentParser(description="抽取 Jira 案例的最小知识库条目")
    parser.add_argument("issue_keys", nargs="+", help="一个或多个 Issue key")
    parser.add_argument("--server", default=os.getenv("JIRA_SERVER", "https://work.fineres.com/"), help="Jira 服务器地址")
    parser.add_argument("--username", default=os.getenv("JIRA_USERNAME"), help="Jira 用户名")
    parser.add_argument("--password", default=os.getenv("JIRA_PASSWORD"), help="Jira 密码")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="输出格式")
    args = parser.parse_args()

    if not args.username or not args.password:
        print("✗ 请设置 JIRA_USERNAME 和 JIRA_PASSWORD，或用 --username / --password 传入", file=sys.stderr)
        return 1

    jira = connect_jira(args.server, args.username, args.password)
    records = []
    for issue_key in args.issue_keys:
        issue = jira.issue(issue_key)
        records.append(build_record(issue_key, issue, jira))

    if args.format == "json":
        print(json.dumps(records, ensure_ascii=False, indent=2))
    else:
        for idx, record in enumerate(records):
            if idx:
                print("\n" + "=" * 80)
            print_text(record)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
