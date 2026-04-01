# JQL 使用指南

JQL (Jira Query Language) 是 Jira 的查询语言，类似于 SQL。本指南介绍常用的 JQL 语法和查询示例。

## 基本语法

### 结构

```
字段 操作符 值 [AND/OR 字段 操作符 值] [ORDER BY 字段]
```

### 示例

```jql
project = "BI" AND assignee = currentUser() ORDER BY updated DESC
```

## 常用字段

| 字段 | 说明 | 示例值 |
|------|------|--------|
| `project` | 项目 | BI, FDL, FD |
| `assignee` | 经办人 | currentUser(), Anner, EMPTY |
| `reporter` | 报告人 | currentUser(), Anner |
| `status` | 状态 | 研发解决中, 测试组员测试验收中 |
| `issuetype` | Issue 类型 | 一般BUG, 开发测试任务 |
| `priority` | 优先级 | 非常紧急, 紧急, 一般紧急 |
| `created` | 创建时间 | 2026-01-01, -7d |
| `updated` | 更新时间 | 2026-01-09, -1w |
| `resolved` | 解决时间 | 2026-01-05 |
| `due` | 截止时间 | endOfWeek() |
| `text` | 全文搜索 | "登录" |
| `summary` | 标题 | "修复Bug" |
| `description` | 描述 | "崩溃问题" |

## 常用操作符

| 操作符 | 说明 | 示例 |
|--------|------|------|
| `=` | 等于 | `status = "研发解决中"` |
| `!=` | 不等于 | `assignee != currentUser()` |
| `>` | 大于 | `created > "2026-01-01"` |
| `>=` | 大于等于 | `updated >= -7d` |
| `<` | 小于 | `due < endOfWeek()` |
| `<=` | 小于等于 | `created <= startOfDay()` |
| `~` | 包含 | `summary ~ "登录"` |
| `!~` | 不包含 | `summary !~ "测试"` |
| `IN` | 在列表中 | `project IN (BI, FDL)` |
| `NOT IN` | 不在列表中 | `status NOT IN (已解决, 关闭)` |
| `IS` | 是 | `assignee IS EMPTY` |
| `IS NOT` | 不是 | `assignee IS NOT EMPTY` |

## 特殊值和函数

### 用户相关

- `currentUser()` - 当前登录用户
- `EMPTY` - 空值（用于未分配等情况）

### 时间函数

| 函数 | 说明 |
|------|------|
| `now()` | 当前时间 |
| `startOfDay()` | 今天开始 |
| `endOfDay()` | 今天结束 |
| `startOfWeek()` | 本周开始 |
| `endOfWeek()` | 本周结束 |
| `startOfMonth()` | 本月开始 |
| `endOfMonth()` | 本月结束 |
| `startOfYear()` | 今年开始 |
| `endOfYear()` | 今年结束 |

### 相对时间

- `-1d` - 1天前
- `-7d` - 7天前
- `-1w` - 1周前
- `-1M` - 1个月前
- `-1y` - 1年前

## 逻辑运算符

- `AND` - 与（所有条件都满足）
- `OR` - 或（任一条件满足）
- `NOT` - 非（条件不满足）

### 优先级

使用括号控制优先级：

```jql
(project = "BI" OR project = "FDL") AND assignee = currentUser()
```

## 排序

使用 `ORDER BY` 排序结果：

```jql
ORDER BY updated DESC, priority ASC
```

- `ASC` - 升序（默认）
- `DESC` - 降序

## 常用查询示例

### 按项目查询

```jql
# 查询 BI 项目的所有 issues
project = "BI"

# 查询多个项目
project IN (BI, FDL, FD)

# 排除某个项目
project != "BI"
```

### 按经办人查询

```jql
# 查询分配给我的任务
assignee = currentUser()

# 查询未分配的任务
assignee IS EMPTY

# 查询分配给特定用户的任务
assignee = "Anner"

# 查询不是我的任务
assignee != currentUser()
```

### 按状态查询

```jql
# 查询研发中的任务
status = "研发解决中"

# 查询多个状态
status IN ("研发解决中", "测试组员测试验收中")

# 查询非已解决的任务
status != "已解决"
```

### 按类型查询

```jql
# 查询所有 Bug
issuetype = "一般BUG"

# 查询多个类型
issuetype IN ("一般BUG", "客户BUG")

# 排除某些类型
issuetype NOT IN ("测试任务", "子任务")
```

### 按优先级查询

```jql
# 查询紧急任务
priority = "紧急"

# 查询非常紧急和紧急的任务
priority IN ("非常紧急", "紧急")

# 查询高优先级任务（前三个优先级）
priority IN ("非常紧急", "紧急", "一般紧急")
```

### 按时间查询

```jql
# 查询今天创建的任务
created >= startOfDay()

# 查询最近7天更新的任务
updated >= -7d

# 查询上周创建的任务
created >= startOfWeek(-1w) AND created <= endOfWeek(-1w)

# 查询本月创建的任务
created >= startOfMonth()

# 查询明天到期的任务
due >= startOfDay(1d) AND due <= endOfDay(1d)
```

### 全文搜索

```jql
# 在标题和描述中搜索"登录"
text ~ "登录"

# 仅在标题中搜索
summary ~ "登录"

# 仅在描述中搜索
description ~ "崩溃"

# 搜索多个关键词（任一匹配）
text ~ "登录" OR text ~ "注册"
```

### 组合查询

```jql
# 查询我负责的 BI 项目紧急 Bug
project = "BI" AND assignee = currentUser() AND issuetype = "一般BUG" AND priority = "紧急"

# 查询未分配的高优先级任务
assignee IS EMPTY AND priority IN ("非常紧急", "紧急")

# 查询最近更新的待处理任务
status = "待处理" AND updated >= -3d ORDER BY updated DESC

# 查询我报告的未解决 Bug
reporter = currentUser() AND issuetype = "一般BUG" AND status != "已解决"
```

## 高级查询

### 使用子查询（在支持的 Jira 版本中）

```jql
# 查询与我相关的所有 issues（我是经办人或报告人）
assignee = currentUser() OR reporter = currentUser()
```

### 使用自定义字段

```jql
# 查询特定自定义字段的值
customfield_10002 = 5  # Story points = 5

# 查询自定义字段为空
customfield_10002 IS EMPTY
```

### 复杂时间范围

```jql
# 查询本周创建但今天更新的任务
created >= startOfWeek() AND updated >= startOfDay()

# 查询创建超过30天但仍未解决的任务
created <= -30d AND status != "已解决"
```

## 性能优化建议

1. **限制结果数量**: 使用工具的 `-n` 参数限制结果
2. **使用项目过滤**: 总是从项目开始查询
3. **避免 NOT 操作**: `!=` 和 `NOT IN` 可能较慢
4. **使用索引字段**: project, status, assignee 等都有索引

## 调试 JQL

使用 `jql_builder.py` 构建并测试 JQL：

```bash
# 先生成 JQL（不执行）
python scripts/jql_builder.py -p BI -a me -t "一般BUG"

# 检查生成的 JQL 是否正确

# 再执行查询
python scripts/jql_builder.py -p BI -a me -t "一般BUG" -e
```

## 参考资源

- Jira 官方 JQL 文档: https://support.atlassian.com/jira-software-cloud/docs/use-advanced-search-with-jira-query-language-jql/
- 使用 `python scripts/info.py` 查看可用的字段、类型、状态等

## 下一步

- [命令详细说明](commands.md) - 学习如何使用命令
- [使用示例](examples.md) - 查看实际场景案例
