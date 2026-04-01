# 使用示例

本文档提供实际场景下的 Jira Skill 使用案例。

## 目录

1. [日常任务管理](#日常任务管理)
2. [Bug 追踪](#bug-追踪)
3. [项目管理](#项目管理)
4. [团队协作](#团队协作)
5. [报告和统计](#报告和统计)

---

## 日常任务管理

### 场景 1: 查看我今天需要处理的任务

```bash
# 查看分配给我的所有任务
python scripts/search.py my -n 20

# 或者查看我的紧急任务
python scripts/jql_builder.py -a me --priority "紧急" -e
```

**预期输出**:
```
找到 5 个 issues:

[BI-12345] 修复登录页面显示问题
  状态: 研发解决中
  类型: 一般BUG
  优先级: 紧急
  ...
```

### 场景 2: 查看我报告的所有 Bug

```bash
python scripts/jql_builder.py -r me -t "一般BUG" --execute
```

### 场景 3: 每天早上检查最新动态

```bash
# 查看最近更新的10个任务
python scripts/search.py recent -n 10 -s
```

**预期输出（简化格式）**:
```
[TESTEAM-1373] DevSecOps-调度系统搭建 | 组长分配 | Sun.Sun-孙木超
[SLA-336736] 【转三线】fvs地图参数切换偶发性不显示地图边界 | 转研发审核 | Kento-桑和恺
...
```

---

## Bug 追踪

### 场景 4: 查找未分配的高优先级 Bug

```bash
python scripts/jql_builder.py \
  -t "一般BUG" \
  -a unassigned \
  --priority "紧急" \
  --execute
```

### 场景 5: 查看项目中待修复的 Bug

```bash
python scripts/jql_builder.py \
  -p BI \
  -t "一般BUG" \
  -s "研发解决中" \
  -e -n 30
```

### 场景 6: 查找最近7天创建的客户 Bug

```bash
python scripts/jql_builder.py \
  -t "客户BUG" \
  --created-after $(date -d "7 days ago" +%Y-%m-%d) \
  --execute
```

### 场景 7: 查看 Bug 详情和历史变更

```bash
# 先搜索 Bug
python scripts/search.py jql 'project = "BI" AND issuetype = "一般BUG"' -s

# 查看具体 Bug 的详细信息
python scripts/issue.py BI-12345 -c -H
```

**预期输出**:
```
Issue 详情: BI-12345
================================================================================
[BI-12345] 修复登录页面显示问题
  状态: 研发解决中
  ...

评论:
--------------------------------------------------------------------------------
#1 张三 - 2026-01-05T10:30:00.000+0800
已经定位问题，正在修复...

变更历史:
--------------------------------------------------------------------------------
张三 - 2026-01-05T14:20:00.000+0800
  status: 待处理 → 研发解决中
  assignee:  → 张三
```

---

## 工作日志（Worklog）

### 场景 8: 记录工作日志并回看

```bash
# 给 issue 记录耗时（现在开始）
python scripts/worklog.py add BI-12345 -t "1h" -c "排查问题并修复" --started now

# 查看该 issue 的 worklogs
python scripts/worklog.py list BI-12345 -n 20
```

### 场景 7.1: 下载 Issue 附件到临时目录并自动解压

```bash
# 下载附件（会输出 ATTACHMENTS_DIR），zip 会自动解压到同一目录
python scripts/attachments.py download BI-12345

# 分析结束后清理临时目录（建议总是清理）
python scripts/attachments.py cleanup /tmp/jira_BI-12345_xxxxxxxx
```

---

## 项目管理

### 场景 8: 查看项目整体情况

```bash
# 查看 BI 项目最近的任务
python scripts/search.py project BI -n 20

# 查看项目信息
python scripts/info.py projects
```

### 场景 9: 查看项目中未完成的任务

```bash
python scripts/jql_builder.py \
  -p BI \
  -s "待处理" \
  --execute
```

### 场景 10: 查看项目中本周创建的任务

```bash
python scripts/jql_builder.py \
  -p FDL \
  --created-after $(date -d "monday" +%Y-%m-%d) \
  -e
```

### 场景 11: 查看多个项目的任务

```bash
# 使用 JQL 直接搜索
python scripts/search.py jql 'project IN (BI, FDL, FD) ORDER BY updated DESC' -n 30
```

---

## 团队协作

### 场景 12: 查看团队成员的任务分配

```bash
# 查看特定成员的任务
python scripts/jql_builder.py -a "Anner" -p BI --execute
```

### 场景 13: 查找需要帮助的任务（未分配）

```bash
python scripts/jql_builder.py \
  -p BI \
  -a unassigned \
  -t "开发测试任务" \
  --execute
```

### 场景 14: 查看我参与的所有任务（作为经办人或报告人）

```bash
# 使用 JQL 搜索
python scripts/search.py jql 'assignee = currentUser() OR reporter = currentUser()' -n 50
```

---

## 报告和统计

### 场景 15: 生成每日工作报告

```bash
# 查看我今天更新的任务
python scripts/jql_builder.py \
  -a me \
  --updated-after $(date +%Y-%m-%d) \
  -e
```

### 场景 16: 查看本周完成的任务

```bash
python scripts/jql_builder.py \
  -a me \
  -s "已解决" \
  --updated-after $(date -d "monday" +%Y-%m-%d) \
  --execute
```

### 场景 17: 统计项目中的 issue 类型

```bash
# 列出所有 issue 类型
python scripts/info.py issue-types

# 然后查询每种类型的数量
python scripts/search.py jql 'project = "BI" AND issuetype = "一般BUG"' | head -n 5
python scripts/search.py jql 'project = "BI" AND issuetype = "开发测试任务"' | head -n 5
```

---

## 实用工作流

### 工作流 1: 每日晨会前的准备

```bash
#!/bin/bash
echo "=== 我的任务 ==="
python scripts/search.py my -n 10

echo "\n=== 最近更新 ==="
python scripts/search.py recent -n 5 -s

echo "\n=== 未分配的紧急任务 ==="
python scripts/jql_builder.py -a unassigned --priority "紧急" -e
```

### 工作流 2: Bug 修复流程

```bash
# 1. 查找待修复的 Bug
python scripts/search.py jql 'assignee = currentUser() AND issuetype = "一般BUG" AND status = "待处理"' -s

# 2. 查看 Bug 详情
python scripts/issue.py BI-12345 -c

# 3. 修复后，查看我的其他 Bug
python scripts/jql_builder.py -a me -t "一般BUG" -e
```

### 工作流 3: 项目进度跟踪

```bash
#!/bin/bash
PROJECT="BI"

echo "=== 项目: $PROJECT ==="
echo "\n未完成任务:"
python scripts/jql_builder.py -p $PROJECT -s "待处理" -e | grep "找到"

echo "\n进行中任务:"
python scripts/jql_builder.py -p $PROJECT -s "研发解决中" -e | grep "找到"

echo "\n待测试任务:"
python scripts/jql_builder.py -p $PROJECT -s "测试组员测试验收中" -e | grep "找到"
```

---

## 快速参考命令

```bash
# 查看帮助
python scripts/search.py --help
python scripts/jql_builder.py --help
python scripts/issue.py --help
python scripts/info.py --help

# 查看系统信息
python scripts/info.py myself              # 我的信息
python scripts/info.py projects            # 所有项目
python scripts/info.py issue-types         # Issue 类型
python scripts/info.py priorities          # 优先级
python scripts/info.py statuses            # 状态

# 常用搜索
python scripts/search.py my                # 我的任务
python scripts/search.py recent            # 最近更新
python scripts/search.py project BI        # 项目任务

# JQL 构建
python scripts/jql_builder.py -a me -e     # 我的任务
python scripts/jql_builder.py -p BI -e     # 项目任务
python scripts/jql_builder.py -t "一般BUG" -e  # 所有 Bug

# Issue 详情
python scripts/issue.py BI-12345           # 基本信息
python scripts/issue.py BI-12345 -c        # 包含评论
python scripts/issue.py BI-12345 -c -H     # 完整信息
```

---

## 环境变量设置示例

在 `~/.bashrc` 或 `~/.zshrc` 中添加别名：

```bash
# Jira 配置
export JIRA_SERVER="https://work.fineres.com/"
export JIRA_USERNAME="your-username"
export JIRA_PASSWORD="your-password"

# Jira 别名
alias jira-my='python ~/path/to/scripts/search.py my'
alias jira-recent='python ~/path/to/scripts/search.py recent'
alias jira-search='python ~/path/to/scripts/search.py jql'
alias jira-build='python ~/path/to/scripts/jql_builder.py'
alias jira-issue='python ~/path/to/scripts/issue.py'
alias jira-info='python ~/path/to/scripts/info.py'
```

使用别名后：

```bash
jira-my                                    # 查看我的任务
jira-recent -n 5                           # 最近5个更新
jira-build -a me -p BI -e                  # 快速构建查询
jira-issue BI-12345 -c                     # 查看 issue
```

---

## 故障排查

### 问题: 没有找到任何结果

**可能原因**:
1. JQL 语法错误
2. 权限不足
3. 字段名称错误（特别是中文名称）

**解决方案**:
```bash
# 1. 先验证连接
python scripts/info.py myself

# 2. 测试简单查询
python scripts/search.py my

# 3. 检查可用的状态、类型等
python scripts/info.py statuses
python scripts/info.py issue-types

# 4. 使用正确的名称重新查询
python scripts/jql_builder.py -t "一般BUG" -e  # 注意引号
```

---

## 下一步

- [命令详细说明](commands.md) - 查看所有可用参数
- [JQL 使用指南](jql-guide.md) - 深入学习 JQL 语法
- [环境配置指南](setup.md) - 配置和优化环境
