# Router 判定矩阵

## 目标

用低成本规则把性能问题先分到更可能的专项方向。

## 一级判定

### 1. queue_time 高

倾向方向：

- `jvm-gc-analysis`
- 或资源容量/调度方向

说明：

- 更像排队等待、节点忙、worker 不足、环境拥塞

### 2. wait_resource_time 高

倾向方向：

- `jvm-gc-analysis`
- 或资源容量方向

说明：

- 更像资源不足或并发争抢

### 3. plan_time 高

倾向方向：

- `criteria-analysis`

说明：

- 更像条件复杂、公式复杂、查询编译与优化开销高

### 4. run_time 高

倾向方向：

- `metric-analysis`

说明：

- 更像执行期瓶颈，需要看算子热点与执行计划

### 5. 网络异常信号明显

倾向方向：

- `network-analysis`

说明：

- 更像请求传输、节点通信、链路波动问题

### 6. 数据库异常信号明显

倾向方向：

- `database-analysis`

说明：

- 更像源库执行慢、扫描量大、下推不足、索引问题

### 7. 服务端执行不慢但用户仍感知慢

倾向方向：

- `render-analysis`

说明：

- 更像前端渲染或交互层问题

## 多方向并存

不要强制只给一个方向。

默认输出：

- 1 个 `primary_route`
- 0~2 个 `secondary_routes`

常见组合：

- `criteria-analysis + metric-analysis`
- `database-analysis + metric-analysis`
- `network-analysis + render-analysis`

## 输出要求

结论必须包含：

- 当前主方向
- 关键证据
- 缺失材料
- 下一步建议
