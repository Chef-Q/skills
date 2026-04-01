# CrossJoinWithFilterOperator

## 作用
用于没有 join key、但带过滤条件的 cross join 场景。

## 识别方式
- 在 metric 中直接搜索 `CrossJoinWithFilterOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 关注 `multiJoin=true/false`，它用来判断是否触发了复杂 join 路径或多路 join 特征。
- 过滤表达式决定保留哪些数据，也决定公式计算本身是否昂贵。

## 原始整理摘录
- 算子整体描述：表示cross join算子，是一种关联算子。核心作用是对两张表做可控的笛卡尔积，关联信息没有任何join key, 且具体有过滤条件。
- 算子性能描述：cross join算子是一种性能很差的算子,可能会带来严重的数据膨胀。遇到此算子时，需要分析使用此算子的原因。需检查该关联算子是否进行如下优化：
- 是否开启了并发join。即该算子metric中会带 multiJoin=xxx 字样。
- 为false: 表示join无并发。
- 为true: 表示join有并发。
- 相关metric：2026/01/26 16:15:48 ············ [64255]JoinNode [type=INNER on=[] filter=spidergt(__fcol_13,__fcol_9)] outputs=[__fcol_11:Nullable(String), __fcol_12:Nullable(String), __fcol_13:Nullable(Timestamp), __fcol_9:Nullable(Timestamp), __fcol_10:Nullable(Double)]
- 2026/01/26 16:15:48 045 ····················CrossJoinWithFilterOperator[id=64255] [tag:open, metric:count=1, sum=10ms] [tag:next, metric:count=0, sum=371ms, end=371ms]  rows=0 cols=0 multiJoin=true
- 在JoinNode 中，join类型为INNER，但无关联条件on=[] ，具有过滤条件filter=spidergt(__fcol_13,__fcol_9)]。开启并发join优化，即multiJoin=true。

## Metric 示例
```text
是否开启了并发join。即该算子metric中会带 multiJoin=xxx 字样。
相关metric：2026/01/26 16:15:48 ············ [64255]JoinNode [type=INNER on=[] filter=spidergt(__fcol_13,__fcol_9)] outputs=[__fcol_11:Nullable(String), __fcol_12:Nullable(String), __fcol_13:Nullable(Timestamp), __fcol_9:Nullable(Timestamp), __fcol_10:Nullable(Double)]
2026/01/26 16:15:48 045 ····················CrossJoinWithFilterOperator[id=64255] [tag:open, metric:count=1, sum=10ms] [tag:next, metric:count=0, sum=371ms, end=371ms]  rows=0 cols=0 multiJoin=true
在JoinNode 中，join类型为INNER，但无关联条件on=[] ，具有过滤条件filter=spidergt(__fcol_13,__fcol_9)]。开启并发join优化，即multiJoin=true。
```
