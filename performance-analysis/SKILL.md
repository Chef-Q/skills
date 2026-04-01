---
name: performance-analysis
description: 整体性能分析技能。用于处理 FineBI 等场景下的复杂性能问题，先基于性能分析器输出进行总览、锁定最慢查询、识别执行引擎类型、输出清晰的分析路径，再将问题分流到 router-metric、direct-query、network、jvm-gc、render 等子 skill 深入分析。当用户希望做整体性能分析、查看分析路径、先判断该往哪条线排查、或基于性能分析器导出结果做首轮诊断时使用。
---

# Performance Analysis

这是总 skill，不是单一专项分析器。

## 目标

完成以下事情：

1. 读取性能分析器摘要或导出结果
2. 识别多个查询并锁定最慢查询
3. 识别最慢查询的执行引擎类型（例如直连 / 抽取）
4. 输出清晰的分析路径
5. 判断当前更应该进入哪个子 skill
6. 给出证据、置信度、缺失材料和下一步建议

## 分析路径要求

在使用本 skill 时，默认输出“分析路径”。

分析路径至少包含：

1. 先锁定最慢查询
2. 再看该最慢查询的执行引擎
3. 再看该最慢查询的阶段耗时分布
4. 再看该最慢查询的异常信号
5. 再决定主子 skill 与次子 skill
6. 最后说明还缺什么材料

不要只给结论，不给路径。

## 一级路由硬规则

先读：

- `references/analysis-path.md`
- `references/router-decision-matrix.md`
- `references/fragment-extraction.md`

### 先锁定最慢查询，再看执行引擎

如果一个导出文件中包含多个查询，不要把它们混在一起分析。

必须先：

- 识别文件中的所有查询
- 按查询总耗时排序
- 锁定最慢的那个查询

后续所有路由判断、专项分析和结论，都默认只围绕这个最慢查询展开。

在锁定最慢查询后，再看执行引擎。

- 如果执行引擎表示“直连”，优先进入 `direct-query-analysis`
- 如果执行引擎表示“抽取”，优先进入 `router-metric`

### 再看阶段耗时

- `queue_time` / `wait_resource_time` 高：更偏资源或 JVM/GC 方向
- `plan_time` 高：
  - 在直连中可作为 `direct-query-analysis` 的次级证据
  - 在抽取中可作为 `criteria-analysis` 的次级证据
- `run_time` 高：更偏执行期热点方向
- 网络传输显著异常：更偏 network 方向
- 服务端不慢但用户感知慢：更偏 render 方向

## 子 skill

本 skill 的子 skill 包括：

- `router-metric`
- `direct-query-analysis`
- `criteria-analysis`
- `network-analysis`
- `jvm-gc-analysis`
- `render-analysis`

当前优先已具备基础能力的子 skill：

- `router-metric`
- `direct-query-analysis`
- `criteria-analysis`

其他子 skill 若未完善，也要在输出里明确说明“已识别方向，但专项能力未完善”。

## 输出要求

默认输出：

- `analysis_path`
- `primary_route`
- `secondary_routes`
- `confidence`
- `reason`
- `evidence`
- `required_artifacts`
- `ready_for_deep_analysis`

如果主方向材料已齐全并进入专项分析，还必须显式输出：

- `entered_subskill`

自然语言说明里必须包含：

- 我是怎么判断的
- 为什么优先走这个子 skill
- 为什么次选是另外几个子 skill
- 还缺什么
- 如果已经进入子 skill，要明确写出“现在已进入哪个子 skill”

## 硬规则

- 不要跳过“锁定最慢查询”这一步
- 不要跳过执行引擎直接下结论
- 锁定最慢查询后，必须优先尝试提取该查询的完整片段内容
- 如果片段内容在导出文件中以 key + 字典形式拆分存储，必须先完成回表，还原完整片段
- 若最慢查询已具备完整片段，且满足子 skill 输入要求，应自动进入对应子 skill，不要停下来重复确认
- 若最慢查询片段在导出文件中被截断，导致关键 `metric` 段不完整，必须明确要求用户提供原始 `metric`
- 不要把总 skill 当成单个专项分析器
- 不要在材料不足时臆造根因
- 优先输出路径、证据和分流结果
