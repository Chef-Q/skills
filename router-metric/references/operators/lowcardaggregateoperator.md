# LowCardAggregateOperator

## 作用
用于低基数聚合场景，通常说明分组列适合做低基数优化。

## 识别方式
- 在 metric 中直接搜索 `LowCardAggregateOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 关注 `[tag:dict, dictCols=[...]]`，它表示哪些输出列命中了字典列优化。

## 原始整理摘录
- 算子整体描述：表示分组汇总算子，核心作用是数据聚合，包括求和、计数、分组聚合等操作，在各场景均有稳定使用。
- 算子性能描述：该算子用于分组键全是带字典列的场景。分组键都是字典列可认为是一种性能较好的算子。一般性能瓶颈不会出现在此算子中。
- 相关metric：2026/01/26 10:05:54 005 ···LowCardAggregateOperator[id=53549] [tag:open, metric:count=1, sum=13ms] [tag:next, metric:count=1, sum=8ms, end=0ms]  [tag:dict, dictCols=[0]] rows=2 cols=2
- 使用LowCardAggregateOperator的原因是[tag:dict, dictCols=[0]]中表示第[0]列是带字典的列。而[0]列字段名称为c1。而c1是该聚合操作的分组键，即满足分组键全是带字典列的场景。

## Metric 示例
```text
相关metric：2026/01/26 10:05:54 005 ···LowCardAggregateOperator[id=53549] [tag:open, metric:count=1, sum=13ms] [tag:next, metric:count=1, sum=8ms, end=0ms]  [tag:dict, dictCols=[0]] rows=2 cols=2
使用LowCardAggregateOperator的原因是[tag:dict, dictCols=[0]]中表示第[0]列是带字典的列。而[0]列字段名称为c1。而c1是该聚合操作的分组键，即满足分组键全是带字典列的场景。
```
