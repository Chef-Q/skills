# TryLeftOneToNLookupJoinOperator

## 作用
用于 LEFT JOIN，且 join key 个数为 1 的 one-to-n lookup join 场景。

## 识别方式
- 在 metric 中直接搜索 `TryLeftOneToNLookupJoinOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 关注 `[tag:dict, dictCols=[...]]`，它表示哪些输出列命中了字典列优化。
- 关注 `multiJoin=true/false`，它用来判断是否触发了复杂 join 路径或多路 join 特征。
- 关注 `lookupSourceBuilder=...`，它能反映 join 侧采用了哪种 lookup source 构建策略。

## 原始整理摘录
- 算子整体描述：表示left join算子，是一种关联算子。核心作用是以左表为绝对基准，保留左表所有数据行，同时匹配右表符合条件的行；右表无匹配时，用 NULL 填充右表字段。TryLeftOneToNLookupJoinOperator算子用于join key的个数为1,且左右表之间join key的关联为1:1/1:n/n:1。
- 算子性能描述：如果该算子耗时较长，需检查该关联算子是否进行如下优化：
- 是否开启了并发join。即该算子metric中会带 multiJoin=xxx 字样。
- 为false: 表示join无并发。
- 为true: 表示join有并发。
- 是否开启了关联字典优化。即该算子metric中会带lookupSourceBuilder=xxx 字样。
- 为DicMapOneToN：关联字段是一个,关联方式是left,且数据分布是1:N 或N:1
- 为LowCardLookupSourceBuilder：代表是同源字典,也就是左右表的关联字段来自于同表同字段,或者同一字典id
- 为其他字样或为空: 不走优化
- 相关metric：2026/01/26 10:34:17 008 ····TryLeftOneToNLookupJoinOperator[id=58438] [tag:open, metric:count=1, sum=6ms] [tag:next, metric:count=1, sum=11ms, end=0ms] [tag:dynamic, detail:] [tag:dict, dictCols=[0]] rows=4 cols=4 lookupSourceBuilder=DoubleHashOneToNLookupSourceBuilder multiJoin=false
- 使用TryLeftOneToNLookupJoinOperator的原因是关联类型为LEFT，关联字段个数为1。未开启并发join，即multiJoin=false。 未开启关联字典优化，即lookupSourceBuilder=DoubleHashOneToNLookupSourceBuilder，DoubleHashOneToNLookupSourceBuilder为其他字样。

## Metric 示例
```text
算子整体描述：表示left join算子，是一种关联算子。核心作用是以左表为绝对基准，保留左表所有数据行，同时匹配右表符合条件的行；右表无匹配时，用 NULL 填充右表字段。TryLeftOneToNLookupJoinOperator算子用于join key的个数为1,且左右表之间join key的关联为1:1/1:n/n:1。
是否开启了并发join。即该算子metric中会带 multiJoin=xxx 字样。
是否开启了关联字典优化。即该算子metric中会带lookupSourceBuilder=xxx 字样。
相关metric：2026/01/26 10:34:17 008 ····TryLeftOneToNLookupJoinOperator[id=58438] [tag:open, metric:count=1, sum=6ms] [tag:next, metric:count=1, sum=11ms, end=0ms] [tag:dynamic, detail:] [tag:dict, dictCols=[0]] rows=4 cols=4 lookupSourceBuilder=DoubleHashOneToNLookupSourceBuilder multiJoin=false
使用TryLeftOneToNLookupJoinOperator的原因是关联类型为LEFT，关联字段个数为1。未开启并发join，即multiJoin=false。 未开启关联字典优化，即lookupSourceBuilder=DoubleHashOneToNLookupSourceBuilder，DoubleHashOneToNLookupSourceBuilder为其他字样。
```
