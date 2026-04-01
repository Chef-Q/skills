# UnionOperator

## 作用
用于合并多个子结果集。

## 识别方式
- 在 metric 中直接搜索 `UnionOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 先结合对应的 Node 信息，看输入结构、关键参数和样例 metric。

## 原始整理摘录
- 对应转换前的算子是UnionNode，是流式计算算子
- 代表该算子会将上游若干算子的输出合并，会单线程按顺序触发上游算子的计算，即上游的一个算子输出结束后才会输出下一个上游算子的输出。该算子不存在内存问题或性能问题。
- 示例UnionNode的Metric：2026/01/26 15:10:32 ··· [45609]UnionNode [__fcol_0:Nullable(Int), __fcol_1:Nullable(String), __fcol_2:Nullable(String), __fcol_3:Nullable(String), __fcol_4:Nullable(String), __fcol_5:Nullable(String), __fcol_6:Nullable(String), __fcol_7:Nullable(String), __fcol_8:Nullable(String), __fcol_9:Nullable(String), __fcol_10:Nullable(Timestamp), __fcol_11:Nullable(Timestamp), __fcol_12:Nullable(Int), __fcol_13:Nullable(Int), __fcol_14:Nullable(Int), __fcol_15:Nullable(Int), __fcol_16:Nullable(Int), __fcol_17:Nullable(Int), __fcol_18:Nullable(Double), __fcol_19:Nullable(Double), __fcol_20:Nullable(Double), __fcol_21:Nullable(Double), __fcol_22:Nullable(Double), __fcol_23:Nullable(Double), __fcol_24:Nullable(Double), __fcol_25:Nullable(Double), __fcol_26:Nullable(Double)]

## Metric 示例
```text
对应转换前的算子是UnionNode，是流式计算算子
示例UnionNode的Metric：2026/01/26 15:10:32 ··· [45609]UnionNode [__fcol_0:Nullable(Int), __fcol_1:Nullable(String), __fcol_2:Nullable(String), __fcol_3:Nullable(String), __fcol_4:Nullable(String), __fcol_5:Nullable(String), __fcol_6:Nullable(String), __fcol_7:Nullable(String), __fcol_8:Nullable(String), __fcol_9:Nullable(String), __fcol_10:Nullable(Timestamp), __fcol_11:Nullable(Timestamp), __fcol_12:Nullable(Int), __fcol_13:Nullable(Int), __fcol_14:Nullable(Int), __fcol_15:Nullable(Int), __fcol_16:Nullable(Int), __fcol_17:Nullable(Int), __fcol_18:Nullable(Double), __fcol_19:Nullable(Double), __fcol_20:Nullable(Double), __fcol_21:Nullable(Double), __fcol_22:Nullable(Double), __fcol_23:Nullable(Double), __fcol_24:Nullable(Double), __fcol_25:Nullable(Double), __fcol_26:Nullable(Double)]
```
