# TableScanOperator

## 作用
用于扫描底表或物理数据源。

## 识别方式
- 在 metric 中直接搜索 `TableScanOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 关注 `[tag:dict, dictCols=[...]]`，它表示哪些输出列命中了字典列优化。
- 先确认数据源是什么；表扫描、CTE、远端存储的诊断重点不同。

## 原始整理摘录
- 对应转换前的算子是DataSourceNode，是流式计算算子
- 代表此算子是数据读取。一般情况下，这种算子的内存占用小，性能较高。如果该算子性能较差且是本地磁盘存储，可能说明磁盘性能较差或并发压力大；如果是远端存储如Minio或S3，可能说明网络带宽不足等。
- 算子的关键信息包含数据源，它在转换前的DataSourceNode中：
- 数据源：dataSource后的内容，如示例Metric中表示数据源是表T_B1A31B
- 示例DataSourceNode的Metric：2026/01/26 10:24:14 ······ [53976]DataSourceNode [dataSource=tableScan[T_B1A31B], outputs=[gender:Nullable(String), text1_5:Nullable(String), text3_5:Nullable(String), text3:Nullable(String), dec17:Nullable(Double)]]
- 如果该算子后包含tag:dict，那么意味着后面列表dictCols=[N]中的第N列是字典列。如示例Metric中表示第0,1,2,3列为字典列，对应DataSourceNode中outputs里的gender，text1_5，text3_5，text3是字典列。

## Metric 示例
```text
对应转换前的算子是DataSourceNode，是流式计算算子
算子的关键信息包含数据源，它在转换前的DataSourceNode中：
数据源：dataSource后的内容，如示例Metric中表示数据源是表T_B1A31B
示例DataSourceNode的Metric：2026/01/26 10:24:14 ······ [53976]DataSourceNode [dataSource=tableScan[T_B1A31B], outputs=[gender:Nullable(String), text1_5:Nullable(String), text3_5:Nullable(String), text3:Nullable(String), dec17:Nullable(Double)]]
如果该算子后包含tag:dict，那么意味着后面列表dictCols=[N]中的第N列是字典列。如示例Metric中表示第0,1,2,3列为字典列，对应DataSourceNode中outputs里的gender，text1_5，text3_5，text3是字典列。
```
