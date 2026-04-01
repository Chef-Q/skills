# 整体调用逻辑

## 总原则

用户只需要触发总 skill：`performance-analysis`。

总 skill 负责：

- 读取性能分析器结果
- 输出分析路径
- 判断主子 skill 与次子 skill
- 在材料足够时进入专项分析
- 在材料不足时输出缺失材料与下一步建议

子 skill 负责：

- 沿对应方向深入分析
- 输出专项结论、证据、置信度和建议

不要要求用户一开始自己决定该调用哪个子 skill。

---

## 调用顺序

### Step 1：进入总 skill

入口统一为：`performance-analysis`

该阶段只做整体判断，不直接假设问题属于某个专项方向。

### Step 2：识别多个查询并锁定最慢查询

如果导出文件中包含多个查询，必须先：

- 识别所有查询
- 按查询总耗时排序
- 锁定最慢查询

后续分析默认只围绕这个最慢查询展开。

### Step 3：识别最慢查询的执行引擎

优先判断最慢查询的执行引擎类型，例如：

- 直连
- 抽取
- 其他执行引擎形态

这是一级前置条件。

### Step 4：读取最慢查询的阶段耗时与异常信号

重点关注：

- `queue_time`
- `wait_resource_time`
- `plan_time`
- `run_time`
- 网络传输
- 前端渲染
- 数据库异常信号
- GC / 内存信号
- 条件复杂度信号

### Step 5：输出分析路径

总 skill 默认输出分析路径，至少包含：

- 先看了什么
- 为什么这么判断
- 哪些证据支持当前判断
- 为什么优先走这个子 skill
- 为什么另外几个方向只是次选

### Step 6：决定主子 skill 与次子 skill

建议输出：

- `primary_route`
- `secondary_routes`
- `confidence`
- `evidence`
- `required_artifacts`
- `ready_for_deep_analysis`

### Step 7：提取最慢查询的完整片段

若最慢查询的片段内容被拆分存储，必须先：

- 找到最慢查询对应的片段 key
- 回表到字典区域找到完整长文本
- 还原完整片段内容

### Step 8：判断是否进入专项深挖

- 若主方向材料齐全：直接进入对应子 skill，并显式标记已进入该子 skill
- 若主方向材料不足：先输出缺失材料，不进入深挖

### Step 9：专项分析输出结论

子 skill 输出：

- 专项摘要
- 证据
- 最可能的根因方向
- 优化建议
- 缺失材料
- 是否建议转交其他子 skill

---

## 路由优先级

### 一级优先：执行引擎

- 若是直连：优先考虑 `direct-query-analysis`
- 若是抽取：优先考虑 `metric-analysis`

### 二级优先：阶段耗时

- `queue_time` / `wait_resource_time` 高：偏 `jvm-gc-analysis`
- `plan_time` 高：
  - 直连：作为 `direct-query-analysis` 的内部证据
  - 抽取：偏 `criteria-analysis`
- `run_time` 高：
  - 直连 → `direct-query-analysis`
  - 抽取 → `metric-analysis`
- 网络传输高：偏 `network-analysis`
- 前端渲染高：偏 `render-analysis`

### 三级优先：显式异常信号

例如：

- 网络链路异常
- GC / 内存异常
- 前端渲染异常

对于直连场景，SQL / 数据库执行 / criteria 回溯都由 `direct-query-analysis` 内部处理。

### 四级优先：当前已有材料

总 skill 需要判断：

- 是否已有 `metric`
- 是否已有 `optimized info`
- 是否已有 SQL 或可回表得到 SQL
- 是否已有条件表达式 / 参数 / 公式
- 是否已有网络或 GC 证据

材料不足时，不应强行深入。

---

## 子 skill 调用原则

总 skill 不应把所有原始内容整包交给所有子 skill。

应该只把当前命中方向所需的最小材料传给对应子 skill。

例如：

- `metric-analysis`
  - `metric`
  - `optimized_info`
  - `task_state`
- `direct-query-analysis`
  - SQL 或 SQL 片段
  - 执行计划或数据库执行证据
  - 条件回溯所需上下文（仅在需要时）
- `network-analysis`
  - 链路耗时
  - 请求/响应大小
  - 节点信息

---

## 停止条件

总 skill 或子 skill 不应无限追问。

建议规则：

- 默认最多 1 次关键补料
- 如果导出文件内部已经包含最慢查询所需片段，优先在文件内部完成提取，不要先向用户要材料
- 若补料后仍不足以高置信度判断，应明确说明能力边界
- 不要为了维持对话而继续低价值追问
- `direct-query-analysis` 内部采用短路式流程：
  - SQL 层命中明确问题 → 停止，不再继续数据库执行层与 criteria 溯源层
  - SQL 层未命中 → 再看数据库执行层
  - 数据库执行层仍未命中 → 再看 criteria 溯源层

---

## 角色分工

- `performance-analysis`：总入口、总路由、分析路径解释者
- `metric-analysis`：执行器与算子热点分析者
- `direct-query-analysis`：直连查询链路分析者，内部按 SQL → 数据库执行 → criteria 溯源 的顺序短路分析
- `network-analysis`：网络链路分析者
- `jvm-gc-analysis`：资源与 GC 分析者
- `render-analysis`：前端渲染分析者

一句话总结：

- 总 skill 负责“去哪个科室”
- 子 skill 负责“科室内怎么诊断”
- 一旦进入子 skill，应显式告诉用户当前已进入哪个子 skill
