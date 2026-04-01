---
name: kms
description: "基于 Confluence（KMS）进行页面查询/创建/编辑/删除，并把页面内容解析成可读 Markdown。默认空间 DR。"
---

# KMS Skill（Confluence）

用于“用自然语言查/改 KMS（Confluence）页面”的技能：在需要时我会直接调用 Confluence REST API 获取页面内容，并把 storage（XHTML）解析成易读的 Markdown。

## 使用前提（一次配置）

需要在环境里提供 KMS 登录信息：
- `KMS_USERNAME`
- `KMS_PASSWORD`

可选：
- `KMS_SERVER`（默认 `https://kms.fineres.com`）
- `KMS_SPACE`（默认 `DR`）

详细见：`docs/setup.md`

## 写操作安全约束（重要）

- **默认空间是 `DR`**：所有写操作如果不显式指定 `--space`（或未设置 `KMS_SPACE`），会落到 `DR`，存在误写风险
- **所有写操作都需要 `--yes` 显式确认**：创建/更新/删除/移动/复制/发布/附件上传

## 你怎么用（面向使用者）

你只需要说清楚：
- **目标**：要查哪个页面（标题 / Confluence 链接 / pageId）或要在什么空间下创建
- **空间**：默认 `DR`，如果不是请明确
- **操作**：查看 / 创建 / 编辑 / 删除
- **正文**：创建/编辑时给出内容（支持 Markdown；也可以提供 storage XHTML）

我会返回：
- 页面基础信息：`space / id / version / webui`
- 页面正文：解析成 Markdown（便于阅读/复制）

补充：CLI 的 `page get --id` 支持直接传 Confluence webui 链接（会自动解析 pageId，包括短链 `/x/...`）。

## 实现与调试（给维护者）

### 快速自检
```bash
python3 scripts/kms_cli.py info
```

### 限流与探索策略
- 探索脚本优先用 `content search + expand=body.storage` 一次拉取样本，避免逐页请求导致限流：`python3 scripts/explore.py`
- **不要**用创建/编辑/删除来“测试联通性”，查看内容用 `page get` 即可

### Markdown 发布/编辑能力
- 支持常见 Markdown：标题、段落、粗体/斜体、删除线、下划线、链接、图片、列表（含任务列表）、引用、代码块、表格
- 支持本地图片上传为附件，并在页面中引用（Confluence storage: `ac:image` + `ri:attachment`）
- 支持自定义图片大小（输出 `ac:width/ac:height`），例如：
  - `![alt](./a.png){width=320}`
  - `![alt](./a.png){width=320 height=200}`
  - `![alt](./a.png =320x200)`
- 支持锚点/标题 ID（会转为 Confluence `anchor` 宏）：`## 标题 {#my-anchor}`

### storage→Markdown 宏降级规则（重要）

KMS 页面正文采用 Confluence storage（XHTML + 宏）。解析为 Markdown 时，部分宏会“降级渲染”，规则如下：

- **完整/接近完整渲染**
  - `code`：转为 fenced code block（```lang ...```）
  - `expand`：转为 `<details><summary>...</summary>...</details>`
  - `view-file`：转为附件链接 `[附件: xxx](...)`
  - `jira`：若有 `key` 则转为 Jira 链接 `[KEY-123](...)`；否则输出简短提示
  - `status`：转为内联标记，例如 `[变好 (Green)]`

- **占位提示（建议去 KMS 页面查看真实效果）**
  - `toc`：输出 `> 目录（toc 宏）：建议在 KMS 页面查看`
  - `children`：输出 `> 子页面列表（children 宏）：建议在 KMS 页面查看`
  - `livesearch`：输出 `> 搜索框（livesearch 宏）：建议在 KMS 页面查看`
  - `contributors`：输出 `> 贡献者（contributors 宏）：建议在 KMS 页面查看`

- **告警/提示类宏（统一降级为引用块）**
  - `info` / `note` / `warning` / `tip` / `panel`：转为 `> **TITLE** ...` 形式的引用块

- **HTML/嵌入类（保留原样片段，避免误解析）**
  - `html` 宏、以及 `iframe/embed/object`：转为 ```html 代码块保留片段

### 附件上传/下载
- 列出/上传/下载页面附件：`python3 scripts/kms_cli.py attachment ...`
- 下载推荐用 attachment id（更稳定），可先 `attachment ls` 获取 id

### 页面移动/复制
- 移动：`python3 scripts/kms_cli.py page move --id <pageId> --parent-id <targetParentId> --yes`
- 复制：`python3 scripts/kms_cli.py page copy --id <pageId> --space <spaceKey> --title "..." --yes`
- 复制附件：在 copy 基础上加 `--with-attachments`（会产生额外写操作）

### 常用命令
详见：`docs/commands.md`

### Markdown 同步规范（front matter）
- `kms`: 该 md 对应页面的父页面链接（发布时必填）
- `kms_url`: 该 md 对应页面自己的链接（可选；存在则直接更新）
- 发布完成后会自动回写/更新 `kms_url`

### 系统信息（自动探索）
```bash
python3 scripts/explore.py
```

生成的报告在：`docs/kms-system-info.md`
