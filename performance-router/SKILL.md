---
name: performance-router
description: 性能问题分流技能。用于读取性能分析器的摘要或导出结果，先做低成本初筛，判断问题更可能属于 metric、criteria、network、database、jvm-gc、render 等哪个方向，并给出主方向、次方向、证据、置信度、缺失材料和下一步建议。当用户想先判断性能问题该往哪条线查、希望把性能分析器作为总入口、或需要把复杂性能问题分流到不同专项 skill 时使用。
---

# Performance Router

把当前任务当作“分诊”而不是“终诊”。

## 目标

基于性能分析器产物，完成：

1. 初步识别主要瓶颈方向
2. 给出主方向与候选次方向
3. 说明证据与置信度
4. 指出下一步该进入哪个专项 skill
5. 指出继续分析所缺失的材料

不要在这个 skill 里深入做 metric / criteria / network 的完整诊断。

## 输入预期

优先读取已经过整理的性能分析摘要；如果用户给的是导出文件，也先只抽取摘要层信息，不直接做专项深挖。

优先关注这些输入字段：

- `task_meta`
- `stage_metrics`
- `resource_metrics`
- `symptoms`
- `artifacts`
- `raw_summary`

如果输入不是 JSON，也先映射成上述结构再判断。

## 输出格式

默认输出一个“分诊结果”，至少包含：

- `primary_route`
- `secondary_routes`
- `confidence`
- `reason`
- `evidence`
- `required_artifacts`
- `ready_for_deep_analysis`

对用户的自然语言总结要短，重点说明：

- 当前更像哪一类问题
- 为什么
- 下一步该调用哪个专项 skill
- 还缺什么材料

## 路由规则

先读 `references/router-decision-matrix.md`。

按以下顺序判断：

1. 先看阶段耗时分布，判断是排队/资源/编译/执行哪一类主导
2. 再看是否存在明确的专项异常信号（网络、数据库、GC、前端）
3. 给出 1 个主方向和 0~2 个次方向
4. 如果材料不足，明确写出缺失项，不要假装可以深入分析

## 专项衔接

命中方向后，建议进入对应 skill：

- `metric-analysis`
- `criteria-analysis`
- `network-analysis`
- `database-analysis`
- `jvm-gc-analysis`
- `render-analysis`

如果某个专项 skill 当前尚未建设完成，也要明确告知“已识别方向，但专项能力未完善”。

## 硬规则

- 不要把 Router 当成全量诊断器
- 不要在缺乏专项材料时输出过度具体的根因
- 不要把所有原始导出内容整包塞给大模型
- 优先规则判断，LLM 只负责解释和总结
- 输出要像“分诊单”，不是长篇技术报告
