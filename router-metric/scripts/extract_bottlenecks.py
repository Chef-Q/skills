import re


DATE_SPLIT_RE = re.compile(r"(\d{4}/\d{2}/\d{2})")
METRIC_ROW_RE = re.compile(
    r"(\d{3})\s+([·\.]*)([a-zA-Z]\w+)(?:.*?id=(\d+))?.*?tag:next.*?sum=(\d+)ms",
    re.DOTALL,
)
TASK_STATE_RE = re.compile(
    r"(queue_time|wait_resource_time|plan_time|start_time|run_time|finish_time)\s*[=:]\s*(\d+)"
)
RESOURCE_PATTERNS = {
    "peak_heap": re.compile(r"heap(?:\s+memory)?[^\n]*?(\d+(?:\.\d+)?\s*[KMGTP]?B)", re.IGNORECASE),
    "peak_direct_memory": re.compile(r"direct(?:\s+memory)?[^\n]*?(\d+(?:\.\d+)?\s*[KMGTP]?B)", re.IGNORECASE),
    "max_memory": re.compile(r"max(?:\s+memory)?[^\n]*?(\d+(?:\.\d+)?\s*[KMGTP]?B)", re.IGNORECASE),
}
TECH_COL_RE = re.compile(r"__(?:fcol|pcol)_\w+")
ROWS_RE = re.compile(r"rows\s*[=:]\s*(\d+)", re.IGNORECASE)
COLS_RE = re.compile(r"cols\s*[=:]\s*(\d+)", re.IGNORECASE)
DICT_COLS_RE = re.compile(r"dictCols\s*[=:]\s*\[([^\]]*)\]", re.IGNORECASE)


def _normalize_log(raw_log) -> str:
    if isinstance(raw_log, list):
        return "\n".join([str(x) for x in raw_log if x])
    return str(raw_log)


def _safe_int_match(pattern, text):
    match = pattern.search(text)
    return int(match.group(1)) if match else None


def _parse_dict_cols(text):
    match = DICT_COLS_RE.search(text)
    if not match:
        return []
    raw = match.group(1).strip()
    if not raw:
        return []
    values = []
    for item in raw.split(","):
        item = item.strip()
        if item.isdigit():
            values.append(int(item))
    return values


def _extract_task_state(base_log):
    values = {
        "queue_time": None,
        "wait_resource_time": None,
        "plan_time": None,
        "start_time": None,
        "run_time": None,
        "finish_time": None,
    }
    for key, value in TASK_STATE_RE.findall(base_log):
        values[key] = int(value)
    return values


def _extract_resource_summary(base_log):
    result = {
        "peak_heap": None,
        "peak_direct_memory": None,
        "max_memory": None,
    }
    for key, pattern in RESOURCE_PATTERNS.items():
        match = pattern.search(base_log)
        if match:
            result[key] = match.group(1)
    return result


def _parse_metric_nodes(metric_lines):
    nodes = []
    for idx, line in enumerate(metric_lines, start=1):
        match = METRIC_ROW_RE.search(line)
        if not match:
            continue

        line_seq = int(match.group(1))
        name = match.group(3)
        op_id = match.group(4) if match.group(4) else str(line_seq)
        total = int(match.group(5))
        depth = len(match.group(2))

        nodes.append(
            {
                "name": name,
                "id": op_id,
                "depth": depth,
                "total_time_ms": total,
                "max_child_time_ms": 0,
                "self_time_ms": 0,
                "children": [],
                "parent_id": None,
                "metric_line_no": idx,
                "metric_raw_line": line,
                "metric_parsed": {
                    "rows": _safe_int_match(ROWS_RE, line),
                    "cols": _safe_int_match(COLS_RE, line),
                    "dictCols": _parse_dict_cols(line),
                },
            }
        )

    count = len(nodes)
    for i in range(count):
        curr = nodes[i]
        for j in range(i + 1, count):
            parent = nodes[j]
            if parent["depth"] < curr["depth"]:
                if not ("Scan" in parent["name"] or "DataSource" in parent["name"]):
                    parent["children"].append(curr)
                    curr["parent_id"] = parent["id"]
                    break

    for node in nodes:
        max_child = max([child["total_time_ms"] for child in node["children"]], default=0)
        node["max_child_time_ms"] = max_child
        node["self_time_ms"] = max(0, node["total_time_ms"] - max_child)

    return nodes


def _pick_top_operators(nodes, top_n=3):
    sorted_nodes = sorted(nodes, key=lambda x: x["self_time_ms"], reverse=True)
    top_items = []
    seen_ids = set()

    for node in sorted_nodes:
        if len(top_items) >= top_n:
            break
        if node["id"] in seen_ids:
            continue
        seen_ids.add(node["id"])
        top_items.append(node)

    return top_items


def _extract_section_lines(lines, header):
    start_idx = None
    end_idx = len(lines)
    for idx, line in enumerate(lines):
        if header in line:
            start_idx = idx
            break
    if start_idx is None:
        return [], None

    for idx in range(start_idx + 1, len(lines)):
        lower = lines[idx].strip().lower()
        if lower.endswith("info:") or lower == "metric:" or "stage[" in lower:
            end_idx = idx
            break

    return lines[start_idx:end_idx], start_idx + 1


def _find_context_block(lines, hit_indexes, radius=2):
    picked = []
    seen = set()
    for idx in hit_indexes:
        start = max(0, idx - radius)
        end = min(len(lines), idx + radius + 1)
        for pos in range(start, end):
            if pos in seen:
                continue
            seen.add(pos)
            picked.append((pos, lines[pos]))
    picked.sort(key=lambda x: x[0])
    return picked


def _extract_optimized_nodes(optimized_lines, top_ids):
    result = {}
    tech_aliases = set()

    for op_id in top_ids:
        bracket_key = f"[{op_id}]"
        id_key = f"id={op_id}"
        hit_indexes = [
            idx
            for idx, line in enumerate(optimized_lines)
            if bracket_key in line or id_key in line
        ]
        if not hit_indexes:
            continue

        block = _find_context_block(optimized_lines, hit_indexes, radius=3)
        raw_lines = [line for _, line in block]
        raw_joined = "\n".join(raw_lines)
        tech_aliases.update(TECH_COL_RE.findall(raw_joined))

        node_line = optimized_lines[hit_indexes[0]]
        node_type_match = re.search(r"\]\s*([A-Za-z]+Node)", node_line)
        node_type = node_type_match.group(1) if node_type_match else None
        result[op_id] = {
            "node_type": node_type,
            "line_no": hit_indexes[0] + 1,
            "node_raw_line": node_line,
            "context_lines": raw_lines,
        }

    return result, sorted(tech_aliases)


def _extract_project_alias_mapping(line):
    mappings = {}
    segment_start = line.find("ProjectNode [")
    segment = line[segment_start:] if segment_start != -1 else line
    for match in re.finditer(r"([^,\[]+?)\s+as\s+(__(?:fcol|pcol)_\w+)", segment):
        source_expr = match.group(1).strip()
        alias = match.group(2).strip()
        mappings[alias] = {
            "resolved_name": source_expr,
            "resolved_expr": source_expr,
            "confidence": "high",
        }
    return mappings


def _extract_aggregate_alias_mapping(line):
    mappings = {}
    pattern = re.compile(
        r"alias:(__(?:fcol|pcol)_\w+),operands:\[([^\]]+)\]",
        re.IGNORECASE,
    )
    for match in pattern.finditer(line):
        alias = match.group(1).strip()
        source_expr = match.group(2).strip()
        source_name = source_expr.split(":", 1)[0].strip()
        mappings[alias] = {
            "resolved_name": source_name,
            "resolved_expr": source_expr,
            "confidence": "high",
        }
    return mappings


def _build_alias_mapping(optimized_lines):
    mapping = {}
    for idx, line in enumerate(optimized_lines):
        if "ProjectNode" in line:
            for alias, data in _extract_project_alias_mapping(line).items():
                mapping[alias] = {
                    **data,
                    "line_no": idx + 1,
                    "evidence_line": line,
                }
        if "AggregateNode" in line:
            for alias, data in _extract_aggregate_alias_mapping(line).items():
                mapping[alias] = {
                    **data,
                    "line_no": idx + 1,
                    "evidence_line": line,
                }
    return mapping


def _collect_relevant_aliases(optimized_nodes):
    aliases = []
    seen = set()
    for node in optimized_nodes.values():
        for line in node.get("context_lines", []):
            for alias in TECH_COL_RE.findall(line):
                if alias in seen:
                    continue
                seen.add(alias)
                aliases.append(alias)
    return aliases


def _should_keep_lineage(alias, mapping):
    resolved_name = mapping.get("resolved_name")
    resolved_expr = mapping.get("resolved_expr")
    if not resolved_name and not resolved_expr:
        return False

    candidate = (resolved_expr or resolved_name or "").strip()
    if not candidate:
        return False

    if alias == candidate:
        return False

    if candidate.startswith("__") and "(" not in candidate:
        return False

    return True


def _resolve_column_lineage(optimized_lines, aliases):
    results = []
    alias_mapping = _build_alias_mapping(optimized_lines)
    for alias in aliases:
        hit_indexes = [idx for idx, line in enumerate(optimized_lines) if alias in line]
        if not hit_indexes:
            continue

        mapping = alias_mapping.get(alias, {})
        if not _should_keep_lineage(alias, mapping):
            continue

        idx = hit_indexes[0]
        block = _find_context_block(optimized_lines, [idx], radius=2)
        raw_lines = [line for _, line in block]

        results.append(
            {
                "alias": alias,
                "resolved_name": mapping.get("resolved_name"),
                "resolved_expr": mapping.get("resolved_expr"),
                "line_no": mapping.get("line_no", idx + 1),
                "evidence_lines": raw_lines,
                "confidence": mapping.get("confidence", "low"),
            }
        )

    return results


def main(raw_log) -> dict:
    log_content = _normalize_log(raw_log)

    fail_response = {
        "bottleneck_summary": "WARNING: data processing error",
        "search_keywords": "",
        "meta": {
            "truncated": False,
            "raw_chars": len(log_content) if log_content else 0,
            "base_chars": 0,
            "has_analyzed_info": False,
            "has_optimized_info": False,
            "has_metric": False,
        },
        "task_state_time": {},
        "resource_summary": {},
        "top_operators": [],
        "optimized_nodes": {},
        "column_lineage": [],
        "clean_log": "",
    }

    if not log_content or log_content == "None":
        fail_response["bottleneck_summary"] = "input is empty"
        return fail_response

    try:
        clean_content = DATE_SPLIT_RE.sub(r"\n\1", log_content)

        s_idx = clean_content.find("analyzed info:")
        e_idx = clean_content.find("optimized info:")

        if s_idx != -1 and e_idx != -1:
            base_log = clean_content[:s_idx] + "\n[Analyzed Info Removed]\n" + clean_content[e_idx:]
        else:
            base_log = clean_content

        raw_lines = base_log.split("\n")
        optimized_lines, _ = _extract_section_lines(raw_lines, "optimized info:")
        metric_lines, _ = _extract_section_lines(raw_lines, "metric:")

        nodes = _parse_metric_nodes(metric_lines)
        top_nodes = _pick_top_operators(nodes, top_n=3)
        top_ids = [node["id"] for node in top_nodes]
        optimized_nodes, tech_aliases = _extract_optimized_nodes(optimized_lines, top_ids)
        relevant_aliases = _collect_relevant_aliases(optimized_nodes)
        ordered_aliases = []
        seen_aliases = set()
        for alias in tech_aliases + relevant_aliases:
            if alias in seen_aliases:
                continue
            seen_aliases.add(alias)
            ordered_aliases.append(alias)
        column_lineage = _resolve_column_lineage(optimized_lines, ordered_aliases)

        top_items = []
        keywords = []
        for idx, node in enumerate(top_nodes, start=1):
            keywords.append(node["name"])
            node["rank"] = idx
            node["children_ids"] = [child["id"] for child in node["children"]]
            del node["children"]
            top_items.append(
                f"{idx}. {node['name']} [ID:{node['id']}] | self time: {node['self_time_ms']}ms"
            )

        clean_log = ""
        max_chars = 30000
        compact_sections = []
        if optimized_lines:
            compact_sections.append("\n".join(optimized_lines[:120]))
        if metric_lines:
            compact_sections.append("\n".join(metric_lines[:120]))
        clean_log = "\n".join(compact_sections)
        truncated = len(clean_log) > max_chars
        if truncated:
            clean_log = clean_log[:max_chars] + "\n\n[...Log Truncated...]"

        return {
            "bottleneck_summary": "\n".join(top_items),
            "search_keywords": " ".join(keywords),
            "meta": {
                "truncated": truncated,
                "raw_chars": len(log_content),
                "base_chars": len(base_log),
                "has_analyzed_info": s_idx != -1,
                "has_optimized_info": bool(optimized_lines),
                "has_metric": bool(metric_lines),
            },
            "task_state_time": _extract_task_state(base_log),
            "resource_summary": _extract_resource_summary(base_log),
            "top_operators": top_nodes,
            "optimized_nodes": optimized_nodes,
            "column_lineage": column_lineage,
            "clean_log": clean_log,
        }

    except Exception as exc:
        fail_response["bottleneck_summary"] = f"script runtime error: {str(exc)}"
        return fail_response
