---
name: router-metric
description: 分析 FineBI/Polars 的 metric 日志，定位性能瓶颈并生成结构化报告。适用于查看 metric 日志、识别 Top 瓶颈算子、通过 id 关联 metric 与 optimized info 节点、解读 TaskStateTime 各阶段耗时、追踪 fcol/pcol 业务字段，并且严格基于算子知识文档与分析流程给出优化建议的场景。
---

# Metric 分析

这个 skill 用于 FineBI/Polars 的 metric 性能分析。

## 强制执行流程

以下流程不是建议，而是必须执行的硬流程。

1. 收到 metric 日志后，必须先运行 `scripts/extract_bottlenecks.py`。
2. 未运行脚本前，禁止直接通读、总结或分析整份原始长日志。
3. 脚本执行完成后，必须先基于脚本输出给出一版“30 秒初判”，用 1-4 句说明最可能的瓶颈方向，例如：`扫描碎片化`、`join 过多顺序执行`、`过滤表达式过重`、`排序/聚合热点`。
4. 后续分析必须优先基于脚本输出的结构化证据继续进行，不得重新把原始长日志作为主输入。
5. 必须围绕 Top3 独立耗时最高的瓶颈算子展开分析；如果有效瓶颈不足 3 个，就按实际数量输出。
6. 必须保留并使用 Top3 耗时算子的完整 `metric` 原始行信息，用于还原运行时现场、核对独立耗时、查看输入输出数据规模。
7. 必须按 `id` 关联 Top3 算子在 `optimized info` 中对应的 Node 信息，并结合这些 Node 信息解释业务场景和执行逻辑。
8. 只要 Top3 相关节点中出现 `__fcol_xx` 或 `__pcol_xx`，就必须做少量关键列回溯，优先还原成可读的业务字段名或业务表达式；不要让列回溯喧宾夺主，不要输出无关的大量技术列链。
9. 在给出瓶颈解释或解决方案之前，必须先阅读对应的算子知识文档。
10. 只有在脚本结果缺失、证据不足、或字段回溯不完整时，才允许按 `id` 或局部上下文按需回查原文片段；禁止重新通读整份原始长日志。
11. 如果算子知识文档没有明确解决方案，则禁止补写经验性建议；最终报告必须输出固定文案：`对不起，知识库中还没有对应的解决方案`。
12. 默认返回报告文件和简短状态说明，而不是把整篇长报告直接铺在聊天里。

## 脚本输出要求

`scripts/extract_bottlenecks.py` 的输出必须作为后续分析的主输入。输出中至少应包含以下结构化证据：

- `top_operators`：Top3 独立耗时最高的算子，必须包含：
  - 算子名称
  - `id`
  - `total_time_ms`
  - `max_child_time_ms`
  - `self_time_ms`
  - 完整 `metric_raw_line`
  - `metric_parsed` 中可解析出的行数、列数、字典列等信息
  - 父子关系信息，如 `parent_id`、`children_ids`
- `optimized_nodes`：Top3 算子在 `optimized info` 中对应的 Node 证据，必须包含：
  - `node_type`
  - `node_raw_line`
  - 必要的上下文行，用于还原现场
- `column_lineage`：辅助索引字段，不是主证据。只保留 Top3 相关节点中少量关键 `__fcol_xx` / `__pcol_xx` 的回溯结果，至少包含：
  - 技术列别名
  - 可解析出的业务字段名或表达式
  - 证据行
  - 置信度
- `task_state_time`：任务阶段耗时
- `resource_summary`：可提取的资源信息
- `meta`：是否截断、原始字符数、是否存在 `optimized info` / `metric`

`clean_log` 只能作为兜底字段存在，不能作为默认主分析输入。默认应尽量短，只保留必要片段，避免把大段原始日志重新带入上下文。

## 硬规则

- 把 `next:sum` 视为火山模型下的累计耗时，而不是算子自身耗时。
- 算子独立耗时 = 当前算子的 `next:sum` - 最大子节点的 `next:sum`。
- `Pre(...)` 表示异步预取上下文，不能当普通算子理解。
- `Join` 和 `Union` 是多源算子，必须检查所有输入源。
- `metric` 表示实际执行，`optimized info` 表示优化后的执行计划。
- 使用 `id` 关联 `metric` 算子和 `optimized info` 节点。
- 不要脱离算子知识文档和分析流程臆造根因或解决方案。
- 如果知识库只提供“识别方式”“分析重点”“优化是否开启的判断”，而没有明确解决方案段落，则最终报告中“建议解决方案”必须原样输出：`对不起，知识库中还没有对应的解决方案`。
- 最终报告里使用“算子独立耗时”，不要使用模糊的“算子耗时”。
- 只针对最高耗时的瓶颈算子给出明确解决方案；如果知识库里没有对应方案，必须直接说明。
- 若算子知识文档中没有出现明确、可复述的解决方案内容，禁止输出任何自拟、经验性或通用型优化建议。
- 默认产出规范化的 markdown 报告。
- 默认跟随用户语言；中文会话中默认输出中文。
- 能写文件时，报告默认保存到 workspace 下的 `reports/`。
- 除非用户明确要求在聊天里直接看全文，否则不要把整篇长报告直接粘贴到对话中。
- 如果脚本执行失败，必须明确说明脚本提取失败，并说明当前只能进入受限人工分析模式。
- 受限人工分析模式下，只允许分析用户指定片段或脚本已提取的局部证据，不允许直接通读整份超长日志。

## 阅读顺序

1. `references/metric-overview.md`
2. `references/metric-v1-parsing-rules.md`
3. `references/final-analysis-workflow.md`
4. `references/report-template.md`
5. `references/runtime-metrics.md`
6. `references/column-lineage.md`
7. `references/operators/` 下所需的算子文档

## 当前范围

当前是第一版最小可用版本。

目前已包含：
- metric 结构说明与 V1 解析规则
- 报告工作流与报告模板
- TaskStateTime 阶段耗时说明
- 列溯源说明
- `TableScanOperator` 算子文档
- 一版强制前置的瓶颈提取脚本工作流

目前还不完整：
- `Join`、`Filter`、`Aggregate`、`Sort`、`Project` 等算子专属文档
- 更完善的生产级瓶颈提取脚本
- 更高置信度的列回溯逻辑

当某个算子的知识文档缺失时，使用已有分析流程，并明确说明能力边界，不要靠猜测补结论。
