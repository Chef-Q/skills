# FilterOperator

## 作用
用于执行过滤表达式。

## 识别方式
- 在 metric 中直接搜索 `FilterOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 过滤表达式决定保留哪些数据，也决定公式计算本身是否昂贵。

## 原始整理摘录
- 对应转换前的算子是FilterNode，是流式计算算子
- 代表该算子会对输入数据进行过滤。如果过滤条件能够过滤掉数据，但是过滤掉的数据量很少，由于需要将过滤的结果重新复制一份，所以内存占用相对大一点；性能可能存在问题，需要观察其内部过滤条件使用的公式，如果有文本相关的公式，性能可能较差
- 算子的关键信息是过滤条件，它们在转换前的FilterNode中：
- 过滤条件：FilterNode后的公式表达式，该公式计算结果为true的行会保留，反之丢弃
- 示例FilterNode的Metric：2026/01/26 16:16:39 ··· [65396]FilterNode [spidergt(__fcol_8,0.0)]

## Metric 示例
```text
对应转换前的算子是FilterNode，是流式计算算子
算子的关键信息是过滤条件，它们在转换前的FilterNode中：
过滤条件：FilterNode后的公式表达式，该公式计算结果为true的行会保留，反之丢弃
示例FilterNode的Metric：2026/01/26 16:16:39 ··· [65396]FilterNode [spidergt(__fcol_8,0.0)]
```
