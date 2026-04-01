# Router 判定矩阵

## 一级前置：先锁定最慢查询，再看执行引擎

如果文件里有多个查询，先按查询总耗时锁定最慢查询。

后续所有路由判断只针对这个最慢查询。

## 执行引擎

### 直连

若执行引擎为直连：

- 优先进入 `direct-query-analysis`
- 由该子 skill 内部按 `SQL -> 数据库执行 -> criteria溯源` 的顺序分析
- 如果 SQL 层已经命中明确问题，应在 SQL 层停止，不继续下钻
- 若网络阶段异常明显：追加 `network-analysis`

### 抽取

若执行引擎为抽取：

- 执行阶段高：优先 `metric-analysis`
- 若计划编译高：次选 `criteria-analysis`
- 若资源等待高：追加 `jvm-gc-analysis`

## 二级参考：阶段耗时

### queue_time 高

倾向：

- `jvm-gc-analysis`
- 资源容量方向

### wait_resource_time 高

倾向：

- `jvm-gc-analysis`
- 资源竞争方向

### plan_time 高

倾向：

- 抽取场景：`criteria-analysis`
- 直连场景：作为 `direct-query-analysis` 内部 SQL/计划复杂度证据

### run_time 高

倾向：

- 若直连：优先 `direct-query-analysis`
- 若抽取：优先 `metric-analysis`

### 网络传输高

倾向：

- `network-analysis`

### 前端渲染高

倾向：

- `render-analysis`

## 输出要求

必须同时说明：

- 执行引擎
- 阶段证据
- 最终主方向
- 次方向
- 下一步需要的材料
