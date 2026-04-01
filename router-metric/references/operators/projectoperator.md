# ProjectOperator

## 作用
用于执行投影、改名和表达式计算。

## 识别方式
- 在 metric 中直接搜索 `ProjectOperator`。
- 通常需要结合它前面的计划节点信息一起看，例如 `AggregateNode`、`JoinNode`、`SortNode`、`FilterNode`、`ProjectNode`、`DataSourceNode`。

## 分析重点
- 投影表达式里如果包含复杂公式、cast 或函数嵌套，通常值得单独关注。

## 原始整理摘录
- 对应转换前的算子是ProjectNode，是流式计算算子
- 代表该算子会对输入数据进行投影变换，如改变列名、构建新列、裁剪列等。没有内存问题；性能可能存在问题，需要观察其内部构建新列使用的公式，如果有文本相关的公式，性能可能较差
- 算子的关键信息是每个列的投影变换方式，它们在转换前的ProjectNode中：
- 改变列名：如示例Metric中的__fcol_0 as __fcol_4，表示将列__fcol_0的名字改变为__fcol_4
- 构建新列：如示例Metric中的spidercast(spideradd(CAST(__fcol_0,"Nullable(Long)"),CAST(1,"Nullable(Long)")),"Nullable(Double)") as __fcol_8，表示使用公式构建一个新的列，该列的名字为__fcol_8，构建方式是使用上游算子输出的__fcol_0列进行一系列公式计算得到
- 示例ProjectNode的Metric：2026/01/26 16:16:39 ······ [65346]ProjectNode [__fcol_0 as __fcol_4, __fcol_1 as __fcol_5, __fcol_2 as __fcol_6, __fcol_3 as __fcol_7, spidercast(spideradd(CAST(__fcol_0,"Nullable(Long)"),CAST(1,"Nullable(Long)")),"Nullable(Double)") as __fcol_8]

## Metric 示例
```text
对应转换前的算子是ProjectNode，是流式计算算子
算子的关键信息是每个列的投影变换方式，它们在转换前的ProjectNode中：
改变列名：如示例Metric中的__fcol_0 as __fcol_4，表示将列__fcol_0的名字改变为__fcol_4
构建新列：如示例Metric中的spidercast(spideradd(CAST(__fcol_0,"Nullable(Long)"),CAST(1,"Nullable(Long)")),"Nullable(Double)") as __fcol_8，表示使用公式构建一个新的列，该列的名字为__fcol_8，构建方式是使用上游算子输出的__fcol_0列进行一系列公式计算得到
示例ProjectNode的Metric：2026/01/26 16:16:39 ······ [65346]ProjectNode [__fcol_0 as __fcol_4, __fcol_1 as __fcol_5, __fcol_2 as __fcol_6, __fcol_3 as __fcol_7, spidercast(spideradd(CAST(__fcol_0,"Nullable(Long)"),CAST(1,"Nullable(Long)")),"Nullable(Double)") as __fcol_8]
```
