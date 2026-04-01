# Jira 系统信息

本文档记录了公司 Jira 系统的实际配置信息，用于帮助生成正确的 JQL 查询语句。

## 服务器信息

- **服务器地址**: https://work.fineres.com/
- **Jira 版本**: v8.13.24#813024-sha1:6acd17e

---

## 项目列表（前20个常用项目）

| 项目 Key | 项目名称 | 负责人 |
|----------|----------|--------|
| BI | BI开发 | richie-季明华 |
| FDLSPBP | FDL商业蓝图 | tiny-陈天雱 |
| FFD | Fine+公共组件 | phenex-张孝慈 |
| FD | FineData | hiram |
| FDL | finedatalink | tiny-陈天雱 |
| FE | FineEPM | david-朱超 |
| FET | FineEPM测试系统 | Sissi.Zhao |
| SLNTT | FT测试用例系统 | Lance-李琳彬 |
| FVSTT | FVS测试管理系统 | Doris-李丽丽 |
| GARTNER | Gartner咨询 | Eva.Shang |
| PT | 性能测试 | - |
| SLA | 客户BUG系统 | - |
| TESTEAM | 测试团队 | - |
| REPORT | 报表系统 | - |
| APPS | 应用系统 | - |
| POM | 产品运营管理 | - |

> **注意**: 共72个项目，完整列表可使用 `python scripts/info.py projects` 查看

---

## Issue 类型（常用）

### Bug 相关
- **一般BUG** - 包含测试测出来的BUG以及客户BUG
- **客户BUG** - 客户BUG请在CRM中创建
- **内测BUG** - 内部测试发现的 Bug
- **迭代BUG** - 迭代过程中的 Bug
- **用户BUG** - 用户反馈的 Bug
- **派生bug** - 根因对应的解决层次高于解决方案对应的层次时创建

### 任务相关
- **开发测试任务** - 单纯的开发测试任务，不需要产品，交互等参与
- **迭代任务** - 迭代任务
- **快速任务** - 没有多余流通流程的任务
- **测试任务** - 测试任务
- **任务** - 需要完成的任务
- **开发任务** - 开发任务
- **重构任务** - 重构任务
- **攻坚任务** - 重点攻关任务
- **性能优化任务** - 性能优化相关

### 设计相关
- **交互设计任务** - 交互设计任务
- **视觉设计子任务** - 视觉设计
- **产品研究** - 产品研究任务

### 其他类型
- **需求** - 用户故事
- **故事** - 用户故事
- **Epic** - 大型用户故事，需对其加以细分
- **子任务** - 问题的子任务
- **测试** - Zephyr 测试
- **改良** - 对现有功能或任务的改进或完善

> **注意**: 共170+种类型，完整列表可使用 `python scripts/info.py issue-types` 查看

---

## 优先级

公司使用5级优先级系统：

| 优先级名称 | ID | 使用场景 |
|------------|-----|----------|
| **非常紧急** | 1 | 严重影响生产的问题 |
| **紧急** | 2 | 需要尽快处理的问题 |
| **一般紧急** | 3 | 正常优先级（默认） |
| **不紧急** | 4 | 可以延后处理 |
| **非常不紧急** | 5 | 低优先级任务 |

### JQL 示例

```jql
# 查询紧急和非常紧急的任务
priority IN ("非常紧急", "紧急")

# 查询一般紧急及以上的任务
priority IN ("非常紧急", "紧急", "一般紧急")
```

---

## 状态（常用）

### 开发流程状态
- **待处理** - 等待开始处理
- **需求评估** - 评估该需求的完成耗时等
- **开发评估** - 开发团队评估
- **功能设计** - 功能设计阶段
- **交互设计** - 交互设计阶段
- **视觉设计** - 视觉设计阶段
- **开发** - 功能开发中
- **研发解决中** - 研发正在解决
- **研发组长分配** - 等待组长分配

### 测试流程状态
- **测试用例开发** - 编写测试用例
- **需求测试验收** - 功能完成并进行测试验收
- **测试组员测试验收中** - 测试中
- **需求还原** - 需求还原确认

### 完成状态
- **已解决** - 任务已完成
- **终止开发** - 停止开发

### 其他状态
- **产品侧待分配** - 等待产品分配
- **负责人评估** - 负责人评估中
- **创建者验收** - 创建者验收
- **交付跟踪** - 交付跟踪中
- **售后跟踪** - 售后跟踪

> **注意**: 共200+个状态，完整列表可使用 `python scripts/info.py statuses` 查看

### JQL 示例

```jql
# 查询开发中的任务
status IN ("开发", "研发解决中")

# 查询测试中的任务
status IN ("测试组员测试验收中", "需求测试验收")

# 查询未完成的任务
status NOT IN ("已解决", "终止开发")
```

---

## 自定义字段（部分重要字段）

公司 Jira 配置了 1295 个自定义字段，以下是常用的：

### 任务相关
- **customfield_19200** - 视觉任务难度
- **customfield_11720** - 功能或交互调整耗费时间
- **customfield_12802** - 大类选择
- **customfield_12801** - 问题闭环确认

### 评分相关
- **customfield_11713** - 设计完整度-产品评分
- **customfield_11715** - 设计完整度-测试评分
- **customfield_11714** - 设计合理性-产品评分
- **customfield_11717** - 文档可读性-视觉评分

### 客户相关
- **customfield_19444** - FR客户级别
- **customfield_19445** - 是否当前版本必解决

### 功能模块
- **customfield_19442** - 运维平台功能模块
- **customfield_19443** - demo功能模块
- **customfield_19440** - 九数云功能模块
- **customfield_19441** - 数跨境功能模块

> **注意**: 完整字段列表可使用 `python scripts/info.py fields` 查看

### JQL 示例

```jql
# 查询客户级别为高的任务
customfield_19444 = "高"

# 查询必须当前版本解决的任务
customfield_19445 = "是"
```

---

## 常用 JQL 模式

### 按项目和类型

```jql
# BI 项目的 Bug
project = "BI" AND issuetype = "一般BUG"

# FDL 项目的开发任务
project = "FDL" AND issuetype = "开发测试任务"

# 多个项目的客户 Bug
project IN (BI, FDL, FD) AND issuetype = "客户BUG"
```

### 按优先级和状态

```jql
# 紧急且待处理的任务
priority = "紧急" AND status = "待处理"

# 高优先级的开发中任务
priority IN ("非常紧急", "紧急") AND status = "研发解决中"
```

### 按经办人

```jql
# 当前我正在处理的任务 , 代表目前正在处理, 还没处理结束
assignee = currentUser()

# 未分配的紧急任务
assignee IS EMPTY AND priority = "紧急"

# 责任研发 - 一般是客户问题才会使用
责任研发 = "Anner"
```

### 按时间

```jql
# 今天创建的任务
created >= startOfDay()

# 最近7天更新的任务
updated >= -7d

# 本周创建的任务
created >= startOfWeek()
```

---

## 字段名称对照

在使用 JQL 时，请注意使用正确的字段名称：

| 中文 | 英文字段名 | 示例值 |
|------|------------|--------|
| 项目 | project | BI, FDL |
| 经办人 | assignee | Anner, currentUser() |
| 报告人 | reporter | Anner, currentUser() |
| 状态 | status | 研发解决中, 待处理 |
| 类型 | issuetype | 一般BUG, 开发测试任务 |
| 优先级 | priority | 紧急, 一般紧急 |
| 标题 | summary | 任意文本 |
| 描述 | description | 任意文本 |
| 创建时间 | created | 2026-01-01, -7d |
| 更新时间 | updated | 2026-01-09, startOfDay() |

---

## 使用建议

### 1. 生成 JQL 前先了解系统

```bash
# 查看可用的项目
python scripts/info.py projects

# 查看 issue 类型
python scripts/info.py issue-types

# 查看状态
python scripts/info.py statuses

# 查看优先级
python scripts/info.py priorities
```

### 2. 使用准确的名称

中文名称需要精确匹配，建议：
- 使用引号包裹中文名称：`issuetype = "一般BUG"`
- 参考本文档中的准确名称
- 使用 `info.py` 查看当前系统的准确名称

### 3. 测试 JQL

```bash
# 先生成 JQL
python scripts/jql_builder.py -p BI -t "一般BUG"

# 检查生成的 JQL 是否正确

# 再执行
python scripts/jql_builder.py -p BI -t "一般BUG" -e
```

---

## 更新记录

本文档基于 2026-01-09 的系统探索结果生成。

如需更新，运行：
```bash
python scripts/explore.py > docs/jira-system-info-new.md
```

---

## 相关文档

- [JQL 使用指南](jql-guide.md) - JQL 语法详解
- [命令详细说明](commands.md) - 命令使用方法
- [使用示例](examples.md) - 实际场景案例
