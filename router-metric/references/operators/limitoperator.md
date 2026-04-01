# LimitOperator

## 作用
用于限制输出行数。

## 识别方式
- 在 metric 中直接搜索 `LimitOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 关注 `limit` 与 `offset`，它们直接决定返回规模。

## 原始整理摘录
- 对应转换前的算子是LimitNode，是流式计算算子
- 代表此算子会进行数据量限制。一般情况下，这种算子基本不存在内存占用，性能极高。
- 算子的关键信息包含限制量和偏移量，它们都在转换前的LimitNode中：
- 限制量：limit后的值，如示例Metric中表示限制输出行数为21
- 偏移量：offset后的值，如示例Metric中表示从第0行开始输出
- 示例LimitNode的Metric：2026/01/26 10:24:14 · [53950]LimitNode [limit: 21, offset: 0] outputs=[__fcol_0:Nullable(String), __fcol_1:Nullable(String), __fcol_2:Nullable(String), __fcol_3:Nullable(String), __fcol_6:Nullable(Double)]

## Metric 示例
```text
对应转换前的算子是LimitNode，是流式计算算子
算子的关键信息包含限制量和偏移量，它们都在转换前的LimitNode中：
限制量：limit后的值，如示例Metric中表示限制输出行数为21
偏移量：offset后的值，如示例Metric中表示从第0行开始输出
示例LimitNode的Metric：2026/01/26 10:24:14 · [53950]LimitNode [limit: 21, offset: 0] outputs=[__fcol_0:Nullable(String), __fcol_1:Nullable(String), __fcol_2:Nullable(String), __fcol_3:Nullable(String), __fcol_6:Nullable(Double)]
```
