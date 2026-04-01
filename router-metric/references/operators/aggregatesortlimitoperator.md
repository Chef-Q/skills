# AggregateSortLimitOperator

## 作用
用于聚合后立刻排序并截断结果的场景。

## 识别方式
- 在 metric 中直接搜索 `AggregateSortLimitOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 关注 `[tag:dict, dictCols=[...]]`，它表示哪些输出列命中了字典列优化。
- 先看分组键；分组列的数量、类型、是否命中字典列，通常直接影响性能。
- 先看排序键和排序方向；排序列越多、数据量越大，内存与耗时压力通常越高。
- 关注 `limit` 与 `offset`，它们直接决定返回规模。

## 原始整理摘录
- 算子整体描述: 是一种聚合算子，核心作用是具有排序sort和限制limit组合的聚合场景计算算子，通过复用细粒度分组的计算结果，大幅降低多维度分组聚合的总计算复杂度。
- 算子性能描述：AggregateSortLimitOperator比较占内存,会预先缓存上游全量数据,故目前限制上游数据是2kw行,才可能有此优化。此外，该算子生效条件是聚合列均为字典列。
- 相关metric：
- 2026/01/26 17:43:00 ··· [6603]AggregateNode [group=[__fcol_0, __fcol_1] agg=[[agg:SUM,alias:__fcol_2,operands:[dec17:Nullable(Double)]]] outputs=[__fcol_0, __fcol_1, __fcol_2]]
- 2026/01/26 17:43:00 ·· [6574]SortNode [sortSchema=[__fcol_0(ASC_NULLS_FIRST), __fcol_1(ASC_NULLS_FIRST)], outputs=[__fcol_0:Nullable(String), __fcol_1:Nullable(String), __fcol_2:Nullable(Double)]]
- 2026/01/26 17:43:00 · [6576]LimitNode [limit: 21, offset: 0] outputs=[__fcol_0:Nullable(String), __fcol_1:Nullable(String), __fcol_2:Nullable(Double)]
- 应用AggregateSortLimitOperator算子的前提是聚合AggregateNode+排序SortNode+限制LimitNode
- 2026/01/26 17:43:00 004 ·AggregateSortLimitOperator[id=6603] [tag:open, metric:count=1, sum=12ms] [tag:next, metric:count=1, sum=57ms, end=1ms]  [tag:dict, dictCols=[0, 1]] rows=21 cols=3
- AggregateSortLimitOperator算子中分组字段为group=[__fcol_0, __fcol_1]，分别在outputs中的[0]和[1]。字典信息中[tag:dict, dictCols=[0, 1]] 表示这两个字段都是字典列，即分组字段均为字典列。

## Metric 示例
```text
算子性能描述：AggregateSortLimitOperator比较占内存,会预先缓存上游全量数据,故目前限制上游数据是2kw行,才可能有此优化。此外，该算子生效条件是聚合列均为字典列。
相关metric：
2026/01/26 17:43:00 ··· [6603]AggregateNode [group=[__fcol_0, __fcol_1] agg=[[agg:SUM,alias:__fcol_2,operands:[dec17:Nullable(Double)]]] outputs=[__fcol_0, __fcol_1, __fcol_2]]
2026/01/26 17:43:00 ·· [6574]SortNode [sortSchema=[__fcol_0(ASC_NULLS_FIRST), __fcol_1(ASC_NULLS_FIRST)], outputs=[__fcol_0:Nullable(String), __fcol_1:Nullable(String), __fcol_2:Nullable(Double)]]
2026/01/26 17:43:00 · [6576]LimitNode [limit: 21, offset: 0] outputs=[__fcol_0:Nullable(String), __fcol_1:Nullable(String), __fcol_2:Nullable(Double)]
应用AggregateSortLimitOperator算子的前提是聚合AggregateNode+排序SortNode+限制LimitNode
2026/01/26 17:43:00 004 ·AggregateSortLimitOperator[id=6603] [tag:open, metric:count=1, sum=12ms] [tag:next, metric:count=1, sum=57ms, end=1ms]  [tag:dict, dictCols=[0, 1]] rows=21 cols=3
AggregateSortLimitOperator算子中分组字段为group=[__fcol_0, __fcol_1]，分别在outputs中的[0]和[1]。字典信息中[tag:dict, dictCols=[0, 1]] 表示这两个字段都是字典列，即分组字段均为字典列。
```
