# SortOperator

## 作用
用于对结果集排序。

## 识别方式
- 在 metric 中直接搜索 `SortOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 关注 `[tag:dict, dictCols=[...]]`，它表示哪些输出列命中了字典列优化。
- 先看排序键和排序方向；排序列越多、数据量越大，内存与耗时压力通常越高。

## 原始整理摘录
- 对应转换前的算子是SortNode，是非流式计算算子
- 代表该算子会依据排序列对数据进行排序。因为需要将上游算子输出的所有数据放在内存中，所以内存占用一般很大；性能可能存在问题，需要观察其排序列的性质，如果存在文本列没有字典，那么性能较差，否则性能较好
- 算子的关键信息包含排序列，它在转换前的SortNode中：
- 排序列：sortSchema中的列，如示例Metric中的__fcol_0，__fcol_1和__fcol_2。列名后括号里的DESC_NULLS_LAST和ASC_NULLS_FIRST分别代表按照对应列进行降序排序和升序排序，排序优先级按照列名出现顺序由高到低
- 示例SortNode的Metric：2026/01/26 16:16:39 ····· [65344]SortNode [sortSchema=[__fcol_0(DESC_NULLS_LAST), __fcol_1(ASC_NULLS_FIRST), __fcol_2(ASC_NULLS_FIRST)], outputs=[__fcol_0:Nullable(Int), __fcol_1:Nullable(String), __fcol_2:Nullable(String), __fcol_3:Nullable(Timestamp)]]
- 如果该算子后包含tag:dict，那么意味着后面列表dictCols=[N]中的第N列是字典列。如示例Metric中表示第1,2列为字典列，对应SortNode中outputs里__fcol_1和__fcol_2是字典列。如果该算子的排序键存在不是字典列的文本列，那么性能相对会比较差
- 示例SortOperator的Metric：2026/01/26 16:16:39 004 ······SortOperator[id=65344] [tag:open, metric:count=1, sum=4ms] [tag:next, metric:count=1, sum=35ms, end=0ms]  [tag:dict, dictCols=[1, 2]] rows=10000 cols=4

## Metric 示例
```text
对应转换前的算子是SortNode，是非流式计算算子
算子的关键信息包含排序列，它在转换前的SortNode中：
排序列：sortSchema中的列，如示例Metric中的__fcol_0，__fcol_1和__fcol_2。列名后括号里的DESC_NULLS_LAST和ASC_NULLS_FIRST分别代表按照对应列进行降序排序和升序排序，排序优先级按照列名出现顺序由高到低
示例SortNode的Metric：2026/01/26 16:16:39 ····· [65344]SortNode [sortSchema=[__fcol_0(DESC_NULLS_LAST), __fcol_1(ASC_NULLS_FIRST), __fcol_2(ASC_NULLS_FIRST)], outputs=[__fcol_0:Nullable(Int), __fcol_1:Nullable(String), __fcol_2:Nullable(String), __fcol_3:Nullable(Timestamp)]]
如果该算子后包含tag:dict，那么意味着后面列表dictCols=[N]中的第N列是字典列。如示例Metric中表示第1,2列为字典列，对应SortNode中outputs里__fcol_1和__fcol_2是字典列。如果该算子的排序键存在不是字典列的文本列，那么性能相对会比较差
示例SortOperator的Metric：2026/01/26 16:16:39 004 ······SortOperator[id=65344] [tag:open, metric:count=1, sum=4ms] [tag:next, metric:count=1, sum=35ms, end=0ms]  [tag:dict, dictCols=[1, 2]] rows=10000 cols=4
```
