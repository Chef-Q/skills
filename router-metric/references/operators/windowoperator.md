# WindowOperator

## 作用
该算子用于执行对应的数据处理逻辑。

## 识别方式
- 在 metric 中直接搜索 `WindowOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 关注 `[tag:dict, dictCols=[...]]`，它表示哪些输出列命中了字典列优化。

## 原始整理摘录
- 对应转换前的算子是WindowNode，是非流式计算算子
- 代表此算子是包含了Frame的窗口函数计算，这种算子前置必定包含WindowSortOperator。一般情况下，这种算子的内存占用大，性能较差。
- 算子关键信息包含分组键，排序键和窗口函数，它们都在转换前的WindowNode中：
- 分组键：partition by后，order by前的列，如示例Metric中的__fcol_0和__fcol_1
- 排序键：order by后的列，如示例Metric中__fcol_2和__fcol_3。列名后的DESC_NULLS_LAST和ASC_NULLS_FIRST分别代表按照对应列进行降序排序和升序排序，排序优先级按照列名出现顺序由高到低
- 窗口函数：如示例Metric中的median(inner_1 rows between 1 preceding and 1 following) as __fcol_6，其中median表示窗口函数名，inner_1表示窗口函数的参数列，rows between 1 preceding and 1 following表示窗口的Frame是当前行的前一行到后一行
- 性能高，内存占用较小的窗口函数：sum，avg，min，max，count，standard_deviation，variance，first，last，increasing_id
- 性能差，内存占用较大的窗口函数：distinct_count，median，string_distinct_append，rank，row_number
- 示例WindowNode的Metric：2026/01/26 10:24:14 ··· [53985]WindowNode[median(inner_1 rows between 1 preceding and 1 following) as __fcol_6 over(partition by __fcol_0, __fcol_1 order by __fcol_2 DESC_NULLS_LAST, __fcol_3 ASC_NULLS_FIRST) outputs(__fcol_0, __fcol_1, __fcol_2, __fcol_3, __fcol_6)]
- 如果该算子后包含tag:dict，那么意味着后面列表dictCols=[N]中的第N列是字典列。如示例Metric中表示第0,1,2,3列为字典列，对应WindowNode中outputs里的__fcol_0， __fcol_1，__fcol_2，__fcol_3是字典列。如果该算子的分组键，排序键存在列既不是非字典列，也不是数值列，那么性能相对会更差
- 示例WindowOperator的Metric：WindowOperator[id=53985] [tag:open, metric:count=1, sum=13ms] [tag:next, metric:count=1, sum=73ms, end=0ms]  [tag:dict, dictCols=[0, 1, 2, 3]] rows=20 cols=5

## Metric 示例
```text
对应转换前的算子是WindowNode，是非流式计算算子
代表此算子是包含了Frame的窗口函数计算，这种算子前置必定包含WindowSortOperator。一般情况下，这种算子的内存占用大，性能较差。
算子关键信息包含分组键，排序键和窗口函数，它们都在转换前的WindowNode中：
分组键：partition by后，order by前的列，如示例Metric中的__fcol_0和__fcol_1
排序键：order by后的列，如示例Metric中__fcol_2和__fcol_3。列名后的DESC_NULLS_LAST和ASC_NULLS_FIRST分别代表按照对应列进行降序排序和升序排序，排序优先级按照列名出现顺序由高到低
窗口函数：如示例Metric中的median(inner_1 rows between 1 preceding and 1 following) as __fcol_6，其中median表示窗口函数名，inner_1表示窗口函数的参数列，rows between 1 preceding and 1 following表示窗口的Frame是当前行的前一行到后一行
示例WindowNode的Metric：2026/01/26 10:24:14 ··· [53985]WindowNode[median(inner_1 rows between 1 preceding and 1 following) as __fcol_6 over(partition by __fcol_0, __fcol_1 order by __fcol_2 DESC_NULLS_LAST, __fcol_3 ASC_NULLS_FIRST) outputs(__fcol_0, __fcol_1, __fcol_2, __fcol_3, __fcol_6)]
如果该算子后包含tag:dict，那么意味着后面列表dictCols=[N]中的第N列是字典列。如示例Metric中表示第0,1,2,3列为字典列，对应WindowNode中outputs里的__fcol_0， __fcol_1，__fcol_2，__fcol_3是字典列。如果该算子的分组键，排序键存在列既不是非字典列，也不是数值列，那么性能相对会更差
```
