# GroupingOperator

## 作用
用于无聚合函数的分组计算。通常对应只有 group 字段、agg 为空的聚合场景。

## 识别方式
- 在 metric 中直接搜索 `GroupingOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 关注 `[tag:dict, dictCols=[...]]`，它表示哪些输出列命中了字典列优化。
- 先看分组键；分组列的数量、类型、是否命中字典列，通常直接影响性能。

## 原始整理摘录
- 算子整体描述：表示分组算子，核心作用是无汇总条件的分组计算。即有分组字段，无汇总字段。
- 算子性能描述：该算子耗时过长时，性能瓶颈点基本上在分组过程中。需检查是否使用字典。
- 相关metric：2026/01/26 14:02:56 005 ···GroupingOperator[id=13494] [tag:open, metric:count=1, sum=19ms] [tag:next, metric:count=1, sum=6ms, end=0ms]  [tag:dict, dictCols=[0]] rows=2 cols=1
- 使用GroupingOperator的原因是分组字段group=[__fcol_0]  中具有字段__fcol_0不为空。而汇总字段 agg=[]为空。字典信息中[tag:dict, dictCols=[0]]，字典列为[0]表示算子的输出第0字段具有字典，即字段__fcol_0具有字典。而__fcol_0是分组字段，说明分组字段都使用了字典。

## Metric 示例
```text
相关metric：2026/01/26 14:02:56 005 ···GroupingOperator[id=13494] [tag:open, metric:count=1, sum=19ms] [tag:next, metric:count=1, sum=6ms, end=0ms]  [tag:dict, dictCols=[0]] rows=2 cols=1
使用GroupingOperator的原因是分组字段group=[__fcol_0]  中具有字段__fcol_0不为空。而汇总字段 agg=[]为空。字典信息中[tag:dict, dictCols=[0]]，字典列为[0]表示算子的输出第0字段具有字典，即字段__fcol_0具有字典。而__fcol_0是分组字段，说明分组字段都使用了字典。
```
