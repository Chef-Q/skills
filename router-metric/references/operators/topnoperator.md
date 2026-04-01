# TopNOperator

## 作用
用于排序后只取前 N 行的场景。

## 识别方式
- 在 metric 中直接搜索 `TopNOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 先看排序键和排序方向；排序列越多、数据量越大，内存与耗时压力通常越高。
- 关注 `limit` 与 `offset`，它们直接决定返回规模。

## 原始整理摘录
- 对应转换前的算子是SortNode+LimitNode，且LimitNode的offset+limit&lt;10000，是非流式计算算子
- 代表该算子会取排在最前面的若干行数据。因为使用了堆排序，且对保留的数据量有硬性要求，所以内存占用很小，且一般没有性能问题
- 算子的关键信息包含排序列，限制量和偏移量，它们分别在转换前的SortNode和LimitNode中，获取方式参考SortOperator和LimitOperator的关键信息：
- 示例SortNode和LimitNode的Metric：
- 2026/01/26 10:24:14 ·· [53948]SortNode [sortSchema=[__fcol_0(ASC_NULLS_FIRST), __fcol_1(ASC_NULLS_FIRST), __fcol_2(ASC_NULLS_FIRST), __fcol_3(ASC_NULLS_FIRST)], outputs=[__fcol_0:Nullable(String), __fcol_1:Nullable(String), __fcol_2:Nullable(String), __fcol_3:Nullable(String), __fcol_6:Nullable(Double)]]2026/01/26 10:24:14 · [53950]LimitNode [limit: 21, offset: 0] outputs=[__fcol_0:Nullable(String), __fcol_1:Nullable(String), __fcol_2:Nullable(String), __fcol_3:Nullable(String), __fcol_6:Nullable(Double)]

## Metric 示例
```text
对应转换前的算子是SortNode+LimitNode，且LimitNode的offset+limit&lt;10000，是非流式计算算子
算子的关键信息包含排序列，限制量和偏移量，它们分别在转换前的SortNode和LimitNode中，获取方式参考SortOperator和LimitOperator的关键信息：
示例SortNode和LimitNode的Metric：
2026/01/26 10:24:14 ·· [53948]SortNode [sortSchema=[__fcol_0(ASC_NULLS_FIRST), __fcol_1(ASC_NULLS_FIRST), __fcol_2(ASC_NULLS_FIRST), __fcol_3(ASC_NULLS_FIRST)], outputs=[__fcol_0:Nullable(String), __fcol_1:Nullable(String), __fcol_2:Nullable(String), __fcol_3:Nullable(String), __fcol_6:Nullable(Double)]]2026/01/26 10:24:14 · [53950]LimitNode [limit: 21, offset: 0] outputs=[__fcol_0:Nullable(String), __fcol_1:Nullable(String), __fcol_2:Nullable(String), __fcol_3:Nullable(String), __fcol_6:Nullable(Double)]
```
