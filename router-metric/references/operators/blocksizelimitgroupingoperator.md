# BlockSizeLimitGroupingOperator

## 作用
用于无聚合函数的分组计算，常见于分组结果受 block size 等执行策略影响的场景。

## 识别方式
- 在 metric 中直接搜索 `BlockSizeLimitGroupingOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 先看分组键；分组列的数量、类型、是否命中字典列，通常直接影响性能。

## 原始整理摘录
- 算子整体描述：表示分组算子，核心作用是无汇总条件的分组计算。即有分组字段，无汇总字段。
- 算子性能描述：该算子耗时过长时，性能瓶颈点基本上在分组过程中。需检查是否使用字典。
- 相关metric：2026/01/26 15:16:35 ······ [48001]AggregateNode [group=[__pcol_0, __pcol_1] agg=[] outputs=[__pcol_0, __pcol_1]]
- 2026/01/26 15:16:35 011 ·········BlockSizeLimitGroupingOperator[id=48001] [tag:open, metric:count=1, sum=8ms] [tag:next, metric:count=0, sum=0ms]  rows=0 cols=-1
- 使用BlockSizeLimitGroupingOperator的原因是分组字段group=[__pcol_0, __pcol_1] 具有字段__pcol_0和 __pcol_1不为空。而汇总字段 agg=[]为空。没有出现关键字段[tag:dict,xxx]，说明没有字典相关优化。

## Metric 示例
```text
相关metric：2026/01/26 15:16:35 ······ [48001]AggregateNode [group=[__pcol_0, __pcol_1] agg=[] outputs=[__pcol_0, __pcol_1]]
2026/01/26 15:16:35 011 ·········BlockSizeLimitGroupingOperator[id=48001] [tag:open, metric:count=1, sum=8ms] [tag:next, metric:count=0, sum=0ms]  rows=0 cols=-1
使用BlockSizeLimitGroupingOperator的原因是分组字段group=[__pcol_0, __pcol_1] 具有字段__pcol_0和 __pcol_1不为空。而汇总字段 agg=[]为空。没有出现关键字段[tag:dict,xxx]，说明没有字典相关优化。
```
