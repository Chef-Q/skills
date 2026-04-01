# TopDownHashGroupingSetsAggregatorOperator

## 作用
用于 GROUPING SETS 聚合场景。

## 识别方式
- 在 metric 中直接搜索 `TopDownHashGroupingSetsAggregatorOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 关注 `[tag:dict, dictCols=[...]]`，它表示哪些输出列命中了字典列优化。
- 先看分组键；分组列的数量、类型、是否命中字典列，通常直接影响性能。

## 原始整理摘录
- 算子整体描述: 是一种聚合算子，核心作用是针对GROUPING SETS（分组集）聚合场景的计算算子，通过复用细粒度分组的计算结果，大幅降低多维度分组聚合的总计算复杂度。
- 算子性能描述：TopDownHashGroupingSetsAggregatorOperator在底层实现中做了分组合并和指标合并的优化, 可以认为是一种性能比较好的算子。
- 相关metric：2026/01/26 14:26:15 005 ····················TopDownHashGroupingSetsAggregatorOperator [tag:open, metric:count=1, sum=11ms] [tag:next, metric:count=1, sum=7ms, end=0ms]  [tag:dict, dictCols=[0, 1, 2]] rows=624 cols=5
- 使用TopDownHashGroupingSetsAggregatorOperator的原因是AggregateNode中聚合信息为group=[[__fcol_0, __fcol_1, __fcol_2], [__fcol_0, __fcol_1]]，包含两种分组信息。第一个分组为[__fcol_0, __fcol_1, __fcol_2]，第二个分组为[__fcol_0, __fcol_1]。

## Metric 示例
```text
算子性能描述：TopDownHashGroupingSetsAggregatorOperator在底层实现中做了分组合并和指标合并的优化, 可以认为是一种性能比较好的算子。
相关metric：2026/01/26 14:26:15 005 ····················TopDownHashGroupingSetsAggregatorOperator [tag:open, metric:count=1, sum=11ms] [tag:next, metric:count=1, sum=7ms, end=0ms]  [tag:dict, dictCols=[0, 1, 2]] rows=624 cols=5
使用TopDownHashGroupingSetsAggregatorOperator的原因是AggregateNode中聚合信息为group=[[__fcol_0, __fcol_1, __fcol_2], [__fcol_0, __fcol_1]]，包含两种分组信息。第一个分组为[__fcol_0, __fcol_1, __fcol_2]，第二个分组为[__fcol_0, __fcol_1]。
```
