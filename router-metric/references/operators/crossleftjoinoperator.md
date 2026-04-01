# CrossLeftJoinOperator

## 作用
用于没有 join key 的 LEFT CROSS JOIN 类场景。

## 识别方式
- 在 metric 中直接搜索 `CrossLeftJoinOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 关注 `[tag:dict, dictCols=[...]]`，它表示哪些输出列命中了字典列优化。
- 关注 `multiJoin=true/false`，它用来判断是否触发了复杂 join 路径或多路 join 特征。
- 过滤表达式决定保留哪些数据，也决定公式计算本身是否昂贵。

## 原始整理摘录
- 算子整体描述：表示cross join算子，是一种关联算子。核心作用是对两张表做可控的笛卡尔积，关联信息没有任何join key, 无分组信息且无任何过滤信息。该算子应用于右表为无分组的Agg计算的场景。
- 算子性能描述：CrossLeftJoinOperator算子应用于右表为无分组的Agg计算，可以认为没有膨胀风险。可检查该关联算子是否进行如下优化：
- 是否开启了并发join。即该算子metric中会带 multiJoin=xxx 字样。
- 为false: 表示join无并发。
- 为true: 表示join有并发。
- 相关metric：2026/01/26 17:53:56 035 ·············CrossLeftJoinOperator[id=51900] [tag:open, metric:count=1, sum=14ms] [tag:next, metric:count=1, sum=633ms]  [tag:dict, dictCols=[0, 1]] rows=1248 cols=3 multiJoin=true
- 在JoinNode 中，join类型为LEFT，但无关联条件on=[] ，无额外过滤filter=true。开启并发join优化，即multiJoin=true。

## Metric 示例
```text
算子性能描述：CrossLeftJoinOperator算子应用于右表为无分组的Agg计算，可以认为没有膨胀风险。可检查该关联算子是否进行如下优化：
是否开启了并发join。即该算子metric中会带 multiJoin=xxx 字样。
相关metric：2026/01/26 17:53:56 035 ·············CrossLeftJoinOperator[id=51900] [tag:open, metric:count=1, sum=14ms] [tag:next, metric:count=1, sum=633ms]  [tag:dict, dictCols=[0, 1]] rows=1248 cols=3 multiJoin=true
在JoinNode 中，join类型为LEFT，但无关联条件on=[] ，无额外过滤filter=true。开启并发join优化，即multiJoin=true。
```
