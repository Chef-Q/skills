# WindowBIOperator

## 作用
用于执行窗口函数计算。

## 识别方式
- 在 metric 中直接搜索 `WindowBIOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 关注 `[tag:dict, dictCols=[...]]`，它表示哪些输出列命中了字典列优化。
- 先看分组键；分组列的数量、类型、是否命中字典列，通常直接影响性能。
- 先看排序键和排序方向；排序列越多、数据量越大，内存与耗时压力通常越高。

## 原始整理摘录
- 对应转换前的算子是WindowBINode，是非流式计算算子
- 代表此算子是不包含Frame的窗口函数计算。一般情况下，这种算子的内存占用大，性能较差。
- 算子关键信息包含分组键，排序键和窗口函数，它们都在转换前的WindowBINode中：
- 分组键：groupingKeys中的列，如示例Metric中的gender和text1_5
- 排序键：orders中的列，如示例Metric中的startdt和elemsymbol_104。列名后括号里的DESC_NULLS_LAST和ASC_NULLS_FIRST分别代表按照对应列进行降序排序和升序排序，排序优先级按照列名出现顺序由高到低
- 窗口函数：如示例Metric中的cumulative(id:Nullable(Int)):Nullable(Long) as __fcol_27，其中cumulative表示窗口函数名，id表示窗口函数的参数列
- 性能高，内存占用较小的窗口函数：sum，avg，min，max，count，standard_deviation，variance，first，last，increasing_id，cumulative
- 性能差，内存占用较大的窗口函数：distinct_count，median，string_distinct_append，rank，row_number
- 示例WindowBINode的Metric：2026/01/26 11:16:21 ··· [1460]WindowBINode[cumulative(id:Nullable(Int)):Nullable(Long) as __fcol_27, groupingKeys=[gender:Nullable(String), text1_5:Nullable(String)], orders=[startdt(DESC_NULLS_LAST), elemsymbol_104(ASC_NULLS_FIRST)], outputs=[id:Nullable(Int), orgid:Nullable(String), gender:Nullable(String), text1_5:Nullable(String), text2_5:Nullable(String), text3_5:Nullable(String), text2_12:Nullable(String), text3:Nullable(String), elemsymbol_104:Nullable(String), message2_1w:Nullable(String), startdt:Nullable(Timestamp), dt1:Nullable(Timestamp), int1:Nullable(Int), int2:Nullable(Int), int3:Nullable(Int), int4:Nullable(Int), int5:Nullable(Int), int6:Nullable(Int), dec17:Nullable(Double), dec18:Nullable(Double), dec19:Nullable(Double), dec20:Nullable(Double), dec21:Nullable(Double), dec22:Nullable(Double), dec23:Nullable(Double), dec24:Nullable(Double), dec25:Nullable(Double), __fcol_27:Nullable(Long)]]
- 如果该算子后包含tag:dict，那么意味着后面列表dictCols=[N]中的第N列是字典列。如示例Metric中表示第1-9列为字典列，对应WindowBINode中outputs里从orgid到message2_1w都是字典列。如果该算子的分组键，排序键存在列既不是非字典列，也不是数值列，那么性能相对会更差
- 示例WindowBIOperator的Metric：2026/01/26 11:16:21 003 ···WindowBIOperator[id=1460] [tag:open, metric:count=1, sum=47ms] [tag:next, metric:count=1, sum=84ms]  [tag:dict, dictCols=[1, 2, 3, 4, 5, 6, 7, 8, 9]] rows=10000 cols=28

## Metric 示例
```text
对应转换前的算子是WindowBINode，是非流式计算算子
算子关键信息包含分组键，排序键和窗口函数，它们都在转换前的WindowBINode中：
分组键：groupingKeys中的列，如示例Metric中的gender和text1_5
排序键：orders中的列，如示例Metric中的startdt和elemsymbol_104。列名后括号里的DESC_NULLS_LAST和ASC_NULLS_FIRST分别代表按照对应列进行降序排序和升序排序，排序优先级按照列名出现顺序由高到低
窗口函数：如示例Metric中的cumulative(id:Nullable(Int)):Nullable(Long) as __fcol_27，其中cumulative表示窗口函数名，id表示窗口函数的参数列
示例WindowBINode的Metric：2026/01/26 11:16:21 ··· [1460]WindowBINode[cumulative(id:Nullable(Int)):Nullable(Long) as __fcol_27, groupingKeys=[gender:Nullable(String), text1_5:Nullable(String)], orders=[startdt(DESC_NULLS_LAST), elemsymbol_104(ASC_NULLS_FIRST)], outputs=[id:Nullable(Int), orgid:Nullable(String), gender:Nullable(String), text1_5:Nullable(String), text2_5:Nullable(String), text3_5:Nullable(String), text2_12:Nullable(String), text3:Nullable(String), elemsymbol_104:Nullable(String), message2_1w:Nullable(String), startdt:Nullable(Timestamp), dt1:Nullable(Timestamp), int1:Nullable(Int), int2:Nullable(Int), int3:Nullable(Int), int4:Nullable(Int), int5:Nullable(Int), int6:Nullable(Int), dec17:Nullable(Double), dec18:Nullable(Double), dec19:Nullable(Double), dec20:Nullable(Double), dec21:Nullable(Double), dec22:Nullable(Double), dec23:Nullable(Double), dec24:Nullable(Double), dec25:Nullable(Double), __fcol_27:Nullable(Long)]]
如果该算子后包含tag:dict，那么意味着后面列表dictCols=[N]中的第N列是字典列。如示例Metric中表示第1-9列为字典列，对应WindowBINode中outputs里从orgid到message2_1w都是字典列。如果该算子的分组键，排序键存在列既不是非字典列，也不是数值列，那么性能相对会更差
示例WindowBIOperator的Metric：2026/01/26 11:16:21 003 ···WindowBIOperator[id=1460] [tag:open, metric:count=1, sum=47ms] [tag:next, metric:count=1, sum=84ms]  [tag:dict, dictCols=[1, 2, 3, 4, 5, 6, 7, 8, 9]] rows=10000 cols=28
```
