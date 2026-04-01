# UnnestOperator

## 作用
用于展开数组或嵌套列。

## 识别方式
- 在 metric 中直接搜索 `UnnestOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 先确认数据源是什么；表扫描、CTE、远端存储的诊断重点不同。
- 重点看复制列与展开列；数组长度越大，放大倍数越明显。

## 原始整理摘录
- 对应转换前的算子是UnnestNode，是流式计算算子
- 代表此算子会对数组列进行展开，经过该算子的数据会从N行变成MN行，M表示数组的长度；其他列保持不变；对输入的某一行来说，输出的M行里复制列数据均相同。一般情况下，这种算子由于输出某一行对应的M行时，会复制M次复制列中的该行数据，所以其内存占用相比其他的流式计算算子稍高；性能较高。
- 算子的关键信息包含复制列和展开列，它们都在转换前的UnnestNode中：
- 复制列：replicateCols后的列，如示例Metric中从id到__pcol_1都是复制列
- 展开列：unnestCols后的列，一定是数组类型，如示例Metric中的UNNEST_TEMP_NAME___pcol_1
- 示例UnnestNode的Metric：2026/01/26 13:52:57 ···· [9440]UnnestNode[replicateCols:[id:Nullable(Int), orgid:Nullable(String), gender:Nullable(String), text1_5:Nullable(String), text2_5:Nullable(String), text3_5:Nullable(String), text2_12:Nullable(String), text3:Nullable(String), elemsymbol_104:Nullable(String), message2_1w:Nullable(String), startdt:Nullable(Timestamp), dt1:Nullable(Timestamp), int1:Nullable(Int), int2:Nullable(Int), int3:Nullable(Int), int4:Nullable(Int), int5:Nullable(Int), int6:Nullable(Int), dec17:Nullable(Double), dec18:Nullable(Double), dec19:Nullable(Double), dec20:Nullable(Double), dec21:Nullable(Double), dec22:Nullable(Double), dec23:Nullable(Double), dec24:Nullable(Double), dec25:Nullable(Double), __pcol_0:String, __pcol_1:String], unnestCols:[UNNEST_TEMP_NAME___pcol_1:Array(String)]]
- #CommonTableExpressionConsumer
- 对应转换前的算子是DataSourceNode，本身是流式计算算子，但是第一次触发该算子时，会触发其依赖的cte的构建，这个构建过程是非流式的，即依赖的cte构建完成前会阻塞计算。一般情况下，这种算子因为需要将依赖的cte全量保存在内存中，所以内存占用很大；性能可能存在问题，需要观察其依赖的cte复杂程度及该cte作为数据源被引用的次数，多数情况下cte复杂程度越高，被引用次数越多，则该算子相对的性能越好。
- 代表此算子是数据读取。多个CommonTableExpressionConsumer的数据源相同时，该数据源的全量数据只会在内存中保留一份。
- 算子的关键信息包含数据源，它在转换前的DataSourceNode中：
- 数据源：dataSource后的内容，如示例Metric中表示数据源是cte1
- 示例DataSourceNode的Metric：2026/01/26 15:16:35 ········ [47874]DataSourceNode [dataSource=cte1, outputs=[__fcol_8:Nullable(String), __fcol_36:Nullable(String)]]

## Metric 示例
```text
对应转换前的算子是UnnestNode，是流式计算算子
算子的关键信息包含复制列和展开列，它们都在转换前的UnnestNode中：
复制列：replicateCols后的列，如示例Metric中从id到__pcol_1都是复制列
展开列：unnestCols后的列，一定是数组类型，如示例Metric中的UNNEST_TEMP_NAME___pcol_1
示例UnnestNode的Metric：2026/01/26 13:52:57 ···· [9440]UnnestNode[replicateCols:[id:Nullable(Int), orgid:Nullable(String), gender:Nullable(String), text1_5:Nullable(String), text2_5:Nullable(String), text3_5:Nullable(String), text2_12:Nullable(String), text3:Nullable(String), elemsymbol_104:Nullable(String), message2_1w:Nullable(String), startdt:Nullable(Timestamp), dt1:Nullable(Timestamp), int1:Nullable(Int), int2:Nullable(Int), int3:Nullable(Int), int4:Nullable(Int), int5:Nullable(Int), int6:Nullable(Int), dec17:Nullable(Double), dec18:Nullable(Double), dec19:Nullable(Double), dec20:Nullable(Double), dec21:Nullable(Double), dec22:Nullable(Double), dec23:Nullable(Double), dec24:Nullable(Double), dec25:Nullable(Double), __pcol_0:String, __pcol_1:String], unnestCols:[UNNEST_TEMP_NAME___pcol_1:Array(String)]]
对应转换前的算子是DataSourceNode，本身是流式计算算子，但是第一次触发该算子时，会触发其依赖的cte的构建，这个构建过程是非流式的，即依赖的cte构建完成前会阻塞计算。一般情况下，这种算子因为需要将依赖的cte全量保存在内存中，所以内存占用很大；性能可能存在问题，需要观察其依赖的cte复杂程度及该cte作为数据源被引用的次数，多数情况下cte复杂程度越高，被引用次数越多，则该算子相对的性能越好。
算子的关键信息包含数据源，它在转换前的DataSourceNode中：
数据源：dataSource后的内容，如示例Metric中表示数据源是cte1
```
