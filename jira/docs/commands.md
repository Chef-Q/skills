# 命令详细说明

本文档详细说明 Jira Skill 中所有可用的命令和参数。

## search.py - 搜索 Issues

搜索 Jira issues 的主要工具。

### 基本语法

```bash
python scripts/search.py <command> [options]
```

### 子命令

#### 1. jql - 使用 JQL 搜索

```bash
python scripts/search.py jql "<JQL查询语句>" [options]
```

**参数**:
- `query`: JQL 查询语句（必需）
- `-n, --max-results`: 最大结果数（默认: 50）
- `-s, --simple`: 使用简化格式输出

**示例**:
```bash
# 搜索 BI 项目的所有 Bug
python scripts/search.py jql 'project = "BI" AND issuetype = "一般BUG"'

# 搜索分配给我的任务（简化输出）
python scripts/search.py jql 'assignee = currentUser()' -s -n 20
```

#### 2. my - 查看我的 Issues

```bash
python scripts/search.py my [options]
```

**参数**:
- `-n, --max-results`: 最大结果数（默认: 20）
- `-s, --simple`: 使用简化格式输出

**示例**:
```bash
# 查看我的所有任务
python scripts/search.py my

# 查看我的前10个任务（简化输出）
python scripts/search.py my -n 10 -s
```

#### 3. recent - 查看最近更新的 Issues

```bash
python scripts/search.py recent [options]
```

**参数**:
- `-n, --max-results`: 最大结果数（默认: 10）
- `-s, --simple`: 使用简化格式输出

**示例**:
```bash
# 查看最近更新的5个任务
python scripts/search.py recent -n 5
```

#### 4. project - 查看项目的 Issues

```bash
python scripts/search.py project <project_key> [options]
```

**参数**:
- `project_key`: 项目 key，例如 BI, FDL（必需）
- `-n, --max-results`: 最大结果数（默认: 20）
- `-s, --simple`: 使用简化格式输出

**示例**:
```bash
# 查看 BI 项目的任务
python scripts/search.py project BI

# 查看 FDL 项目的前30个任务
python scripts/search.py project FDL -n 30
```

### 全局参数

所有命令都支持以下全局参数：

- `--server`: Jira 服务器地址（默认: 从环境变量获取）
- `--username`: Jira 用户名（默认: 从环境变量获取）
- `--password`: Jira 密码（默认: 从环境变量获取）

---

## jql_builder.py - JQL 构建器

快速构建 JQL 查询语句的工具。

### 基本语法

```bash
python scripts/jql_builder.py [filters] [options]
```

### 过滤参数

| 参数 | 说明 | 示例 |
|------|------|------|
| `-p, --project` | 项目 key | `--project BI` |
| `-a, --assignee` | 经办人 | `--assignee me` |
| `-r, --reporter` | 报告人 | `--reporter me` |
| `-s, --status` | 状态 | `--status "研发解决中"` |
| `-t, --type` | Issue 类型 | `--type "一般BUG"` |
| `--priority` | 优先级 | `--priority 紧急` |
| `--text` | 全文搜索 | `--text "登录"` |
| `--created-after` | 创建时间晚于 | `--created-after 2026-01-01` |
| `--updated-after` | 更新时间晚于 | `--updated-after 2026-01-05` |
| `--order-by` | 排序方式 | `--order-by "created DESC"` |

### 特殊值

**assignee 参数**:
- `me` 或 `currentUser`: 当前用户
- `unassigned`: 未分配

**reporter 参数**:
- `me` 或 `currentUser`: 当前用户

### 执行参数

- `-e, --execute`: 立即执行生成的 JQL 查询
- `-n, --max-results`: 最大结果数（默认: 20）
- `--simple`: 使用简化格式输出

### 示例

```bash
# 查看我负责的 BI 项目 Bug
python scripts/jql_builder.py -p BI -a me -t "一般BUG"

# 查看未分配的紧急任务并执行
python scripts/jql_builder.py -a unassigned --priority 紧急 --execute

# 查看最近7天创建的任务
python scripts/jql_builder.py --created-after 2026-01-02 -e

# 搜索包含"登录"关键词的任务
python scripts/jql_builder.py --text "登录" --execute
```

---

## issue.py - 查看 Issue 详情

查看单个 issue 的详细信息。

### 基本语法

```bash
python scripts/issue.py <issue_key> [options]
```

### 参数

- `issue_key`: Issue key，例如 BI-12345（必需）
- `-c, --comments`: 显示评论
- `-H, --history`: 显示变更历史

### 示例

```bash
# 查看 issue 基本信息
python scripts/issue.py BI-12345

# 查看 issue 和评论
python scripts/issue.py BI-12345 --comments

# 查看 issue 和变更历史
python scripts/issue.py BI-12345 --history

# 查看完整信息（包括评论和历史）
python scripts/issue.py BI-12345 -c -H
```

---

## worklog.py - 记录/查看工作日志（Worklog）

给 Jira issue 添加工作日志（耗时/备注/开始时间），以及查看该 issue 已有 worklogs。

### 基本语法

```bash
python scripts/worklog.py <command> [options]
```

### 子命令

#### 1. add - 添加 worklog

```bash
python scripts/worklog.py add BI-12345 -t "1h" -c "排查并修复空指针" --started "2026-01-13 10:00"
```

**参数**:
- `issue_key`: Issue key（必需）
- `-t, --time`: 耗时（必需），支持 Jira 格式，例如 `1h` / `30m` / `1h 30m`
- `-c, --comment`: 备注（可选）
- `--started`: 开始时间（可选）：`YYYY-MM-DD` / `YYYY-MM-DD HH:MM` / `now`
- `--no-check-overlap`: 不检测同 issue 当天时间段冲突（默认会检测）
- `--force`: 检测到冲突也强制添加（谨慎）

**示例**:
```bash
# 现在开始，记录 30 分钟
python scripts/worklog.py add BI-12345 -t "30m" -c "快速定位问题" --started now

# 指定开始时间
python scripts/worklog.py add BI-12345 -t "2h" -c "联调 + 回归" --started "2026-01-13 14:00"
```

#### 2. list - 列出 worklogs

```bash
python scripts/worklog.py list BI-12345 -n 20
```

**参数**:
- `issue_key`: Issue key（必需）
- `-n, --max-results`: 最多展示条数（默认 20）
- `--today`: 仅展示今天的 worklog（按 started 日期过滤）
- `--sum`: 额外展示合计耗时

---

## attachments.py - 下载 Issue 附件到临时目录

下载指定 issue 的全部附件到本地临时目录，zip 附件会自动解压到同一目录内。

### 基本语法

```bash
python scripts/attachments.py <command> [options]
```

### 子命令

#### 1. download - 下载附件

```bash
python scripts/attachments.py download <issue_key> [options]
```

**参数**:
- `issue_key`: Issue key，例如 BI-12345（必需）
- `--dir`: 输出目录；不传则自动创建临时目录
- `--no-unzip`: 不自动解压 zip 附件

**输出**:
- `ATTACHMENTS_DIR: <path>`：后续分析与清理用

**示例**:
```bash
# 自动创建临时目录下载（默认会解压 zip）
python scripts/attachments.py download BI-12345

# 指定目录下载
python scripts/attachments.py download BI-12345 --dir /tmp/jira_BI-12345
```

#### 2. cleanup - 清理临时目录

```bash
python scripts/attachments.py cleanup <dir>
```

**说明**:
- 仅允许清理由 `download` 生成/标记过的目录，避免误删

**示例**:
```bash
python scripts/attachments.py cleanup /tmp/jira_BI-12345_xxxxxxxx
```

---

## extract_operator_kb.py - 抽取最小知识库条目

从单个或多个 Jira issue 中抽取最小知识条目，当前固定输出：
- `相关算子`
- `问题场景`
- `解决方案`

抽取逻辑说明：
- 会综合 issue 标题、正文、备注、评论等可读文本
- 优先使用规则识别显式算子、场景和建议
- 会对备注里的关键信息做抽取和拼接，例如“主要耗时在...”“超内存...”“需要业务优化...”
- `解决方案` 优先沉淀为可复用建议，而不是简单照抄原文

### 基本语法

```bash
python scripts/extract_operator_kb.py <issue_key...> [options]
```

### 参数

- `issue_keys`: 一个或多个 Issue key，例如 `BI-194318` `SLA-348810`
- `--server`: Jira 服务器地址（默认: 从环境变量获取）
- `--username`: Jira 用户名（默认: 从环境变量获取）
- `--password`: Jira 密码（默认: 从环境变量获取）
- `--format`: 输出格式，支持 `text` / `json`（默认: `text`）

### 示例

```bash
# 抽取单个案例
python scripts/extract_operator_kb.py BI-194318

# 抽取多个案例并输出 JSON
python scripts/extract_operator_kb.py BI-194318 SLA-348810 --format json
```

---

## build_operator_kb.py - 按算子分组生成知识库文档

将多个 Jira case 按算子分组，输出 Markdown 文档。每个算子下按条目列出：
- 问题场景
- 解决方案
- 来源 issue

### 基本语法

```bash
python scripts/build_operator_kb.py <issue_key...> [options]
```

### 参数

- `issue_keys`: 一个或多个 Issue key
- `--server`: Jira 服务器地址（默认: 从环境变量获取）
- `--username`: Jira 用户名（默认: 从环境变量获取）
- `--password`: Jira 密码（默认: 从环境变量获取）
- `--out`: 输出 Markdown 文件路径

### 示例

```bash
# 直接打印 Markdown
python scripts/build_operator_kb.py BI-194318 SLA-348810

# 输出到文件
python scripts/build_operator_kb.py BI-194318 SLA-348810 --out reports/jira_operator_kb.md
```

---

## info.py - 查看系统信息

查看 Jira 系统信息的工具。

### 基本语法

```bash
python scripts/info.py <command> [options]
```

### 子命令

#### 1. projects - 列出所有项目

```bash
python scripts/info.py projects [options]
```

**参数**:
- `-n, --max-results`: 最大显示数量

**示例**:
```bash
# 列出所有项目
python scripts/info.py projects

# 列出前20个项目
python scripts/info.py projects -n 20
```

#### 2. myself - 显示当前用户信息

```bash
python scripts/info.py myself
```

**示例**:
```bash
python scripts/info.py myself
```

#### 3. fields - 列出所有字段

```bash
python scripts/info.py fields [options]
```

**参数**:
- `--custom-only`: 仅显示自定义字段
- `-n, --max-results`: 最大显示数量（默认: 50）

**示例**:
```bash
# 列出所有字段
python scripts/info.py fields

# 仅列出自定义字段
python scripts/info.py fields --custom-only

# 列出前100个字段
python scripts/info.py fields -n 100
```

#### 4. issue-types - 列出所有 Issue 类型

```bash
python scripts/info.py issue-types
```

**示例**:
```bash
python scripts/info.py issue-types
```

#### 5. priorities - 列出所有优先级

```bash
python scripts/info.py priorities
```

**示例**:
```bash
python scripts/info.py priorities
```

#### 6. statuses - 列出所有状态

```bash
python scripts/info.py statuses [options]
```

**参数**:
- `-n, --max-results`: 最大显示数量（默认: 50）

**示例**:
```bash
# 列出所有状态
python scripts/info.py statuses

# 列出前30个状态
python scripts/info.py statuses -n 30
```

---

## 输出格式

### 标准格式

```
[BI-12345] 修复登录页面显示问题
  状态: 研发解决中
  类型: 一般BUG
  优先级: 紧急
  经办人: 张三
  报告人: 李四
  创建时间: 2026-01-05T10:30:00.000+0800
  更新时间: 2026-01-09T14:20:00.000+0800
  链接: https://work.fineres.com/browse/BI-12345
```

### 简化格式（使用 -s 参数）

```
[BI-12345] 修复登录页面显示问题 | 研发解决中 | 张三
```

---

## 常用命令组合

### 查看我的紧急任务

```bash
python scripts/jql_builder.py -a me --priority 紧急 -e
```

### 查看项目中未分配的 Bug

```bash
python scripts/jql_builder.py -p BI -a unassigned -t "一般BUG" -e
```

### 查看最近3天更新的任务

```bash
python scripts/jql_builder.py --updated-after $(date -d "3 days ago" +%Y-%m-%d) -e
```

### 搜索并查看详情

```bash
# 1. 先搜索
python scripts/search.py my -s

# 2. 查看详情
python scripts/issue.py BI-12345 -c
```

---

## 下一步

- [JQL 使用指南](jql-guide.md) - 学习 JQL 查询语法
- [使用示例](examples.md) - 查看实际使用案例
- [环境配置指南](setup.md) - 配置运行环境
