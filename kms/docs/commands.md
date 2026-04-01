# KMS 命令说明

入口脚本：`python3 scripts/kms_cli.py ...`

## 1. 基础信息

```bash
python3 scripts/kms_cli.py info
```

## 0. Markdown 发布规范（必须）

Markdown 顶部必须有 front matter，并包含：
- `kms`: **父页面链接**（该 md 对应页面的父页面）
- `kms_url`: **当前页面链接**（可选；存在则直接更新该页面）

示例：
```md
---
kms: https://kms.fineres.com/pages/viewpage.action?pageId=360512
kms_url: https://kms.fineres.com/pages/viewpage.action?pageId=123456
---
```

发布规则：
- 上传一个 Markdown 到 KMS 时，若缺少 `kms` 会直接报错提示
- 若 `kms_url` 存在：认为页面已存在，直接更新该页面
- 若 `kms_url` 不存在：在 `kms` 指定的父页面下查找是否已有“同名页面”（默认同名=文件名）
  - 若存在：更新该同名页面
  - 若不存在：创建新页面
- 发布完成后，会自动回写/更新 `kms_url` 为最终页面链接

发布命令（会产生写操作，需要 `--yes`）：
```bash
python3 scripts/kms_cli.py publish --file ./doc.md --yes
```

## 写操作确认与默认空间提示（重要）

- **所有写操作都需要 `--yes`**：`page create/update/delete/move/copy`、`publish`、`attachment upload`
- **默认空间为 `DR`**：建议写操作都显式带 `--space`（或设置 `KMS_SPACE`），避免误写到 `DR`

## 宏降级说明（storage→Markdown）

当你用 `page get --format md` 查看页面时，部分 Confluence 宏会降级渲染：
- `code`：fenced code
- `expand`：`<details>`
- `view-file`：附件链接
- `jira/status`：尽量转为可读的内联文本/链接
- `toc/children/livesearch/contributors`：仅输出占位提示（建议回到 KMS 页面查看真实效果）
- `info/note/warning/tip/panel`：统一降级为引用块
- `html` 宏或嵌入（iframe/embed/object）：输出为 ```html 代码块保留片段

## 2. 空间

列出可见空间：
```bash
python3 scripts/kms_cli.py space ls --limit 50
```

## 3. 页面查看

按 pageId 查看（默认输出 Markdown）：
```bash
python3 scripts/kms_cli.py page get --id 360563
```

按 Confluence webui 链接查看（会自动解析 pageId；也支持短链 `/x/...`）：
```bash
python3 scripts/kms_cli.py page get --id "https://kms.fineres.com/pages/viewpage.action?pageId=360563"
python3 scripts/kms_cli.py page get --id "https://kms.fineres.com/x/QIAF"
```

输出 storage（XHTML）：
```bash
python3 scripts/kms_cli.py page get --id 360563 --format storage
```

输出原始 JSON：
```bash
python3 scripts/kms_cli.py page get --id 360563 --format json
```

## 4. 页面查找（按标题）

```bash
python3 scripts/kms_cli.py page find --space DR --title "接口介绍"
```

## 5. 页面创建

用纯文本创建（会自动转成简单的 `<p>...` storage）：
```bash
python3 scripts/kms_cli.py page create --space DR --title "我的新页面" --body "hello\\nworld" --yes
```

用 Markdown 创建（支持常见 Markdown + 本地图片上传）：
```bash
python3 scripts/kms_cli.py page create --space DR --title "Markdown 页面" --body-file ./doc.md --body-format md --yes
```

Markdown 本地图片路径解析规则：
- 默认以 `--body-file` 所在目录作为图片相对路径根目录
- 可通过 `--images-root` 指定根目录

Markdown 图片大小（会转为 `ac:image ac:width/ac:height`）：
- `![alt](./a.png){width=320}`
- `![alt](./a.png){width=320 height=200}`
- `![alt](./a.png =320x200)`

Markdown 任务列表（会转为 Confluence task list）：
- `- [ ] todo`
- `- [x] done`

Markdown 锚点/标题 ID（会转为 Confluence `anchor` 宏）：
- `## 标题 {#my-anchor}`
- 或单独一行 `{#my-anchor}`

Markdown 删除线/下划线：
- `~~deleted~~`
- `++underlined++`

从文件读取纯文本：
```bash
python3 scripts/kms_cli.py page create --title "我的新页面" --body-file ./note.txt --yes
```

传入 storage（XHTML）直接创建：
```bash
python3 scripts/kms_cli.py page create --title "storage 页面" --body-file ./body.xhtml --body-format storage --yes
```

指定父页面：
```bash
python3 scripts/kms_cli.py page create --title "子页面" --parent-id 360512 --body "..." --yes
```

## 6. 页面更新

更新正文（自动读取当前版本并 +1）：
```bash
python3 scripts/kms_cli.py page update --id 360512 --body-file ./new.txt --yes
```

用 Markdown 更新（会上传 Markdown 中引用的本地图片为附件）：
```bash
python3 scripts/kms_cli.py page update --id 360512 --body-file ./doc.md --body-format md --yes
```

同时改标题：
```bash
python3 scripts/kms_cli.py page update --id 360512 --title "新标题" --body "new content" --yes
```

## 7. 页面移动 / 复制

移动页面到新父页面（会更新页面 version，需要显式确认）：
```bash
python3 scripts/kms_cli.py page move --id 360563 --parent-id 360512 --yes
```

复制页面（创建新页，需要显式确认；默认不复制附件）：
```bash
python3 scripts/kms_cli.py page copy --id 360563 --space DR --parent-id 360512 --title "设计器配置文件 (copy)" --yes
```

复制页面并复制附件（会产生额外写操作，谨慎使用）：
```bash
python3 scripts/kms_cli.py page copy --id 360563 --space DR --title "设计器配置文件 (copy)" --with-attachments --yes
```

## 7. 页面删除

需要显式确认：
```bash
python3 scripts/kms_cli.py page delete --id 360512 --yes
```

## 8. CQL 搜索

```bash
python3 scripts/kms_cli.py search --cql 'space=\"DR\" and type=page and text ~ \"插件\"' --limit 10
```

输出 JSON：
```bash
python3 scripts/kms_cli.py search --cql 'text ~ \"work.fineres.com/browse\"' --format json --limit 3
```

## 9. 附件上传/下载

列出页面附件：
```bash
python3 scripts/kms_cli.py attachment ls --page-id 360563 --limit 50
```

上传附件到页面：
```bash
python3 scripts/kms_cli.py attachment upload --page-id 360563 --file ./a.pdf --yes
```

下载附件（按 attachment id，推荐）：
```bash
python3 scripts/kms_cli.py attachment download --id 360565 --out ./SearchConfig.java
```

下载附件（按文件名；同名取最新版本，建议先 `ls` 确认精确文件名）：
```bash
python3 scripts/kms_cli.py attachment download --page-id 360563 --name "SearchConfig.java" --out .
```
