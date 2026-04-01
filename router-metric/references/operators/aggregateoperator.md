# AggregateOperator

## 作用
用于常规聚合计算，例如 sum、count、avg 等。

## 识别方式
- 在 metric 中直接搜索 `AggregateOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 关注 `[tag:dict, dictCols=[...]]`，它表示哪些输出列命中了字典列优化。

## 原始整理摘录
- 算子整体描述：表示分组汇总算子，核心作用是数据聚合，包括求和、计数、分组聚合等操作，在各场景均有稳定使用。
- 算子性能描述：该算子用于分组键全是不带字典列的场景。非字典分组,可认为性能很慢，是一种性能较差的算子。需给出分组键没有使用字典的原因。
- 相关metric：2026/01/26 09:50:59 005 ···AggregateOperator[id=53369] [tag:open, metric:count=1, sum=6ms] [tag:next, metric:count=1, sum=9ms, end=0ms]  rows=3 cols=2
- 使用AggregateOperator的原因是[tag:dict, dictCols=[0]]中表示第[0]列是带字典的列。而[0]列字段名称为c1。sort1是该聚合操作的分组键，即分组键全是不带字典列的场景。

## Metric 示例
```text
相关metric：2026/01/26 09:50:59 005 ···AggregateOperator[id=53369] [tag:open, metric:count=1, sum=6ms] [tag:next, metric:count=1, sum=9ms, end=0ms]  rows=3 cols=2
使用AggregateOperator的原因是[tag:dict, dictCols=[0]]中表示第[0]列是带字典的列。而[0]列字段名称为c1。sort1是该聚合操作的分组键，即分组键全是不带字典列的场景。
```
