# KMS Skill 配置

## 必须环境变量

- `KMS_USERNAME`
- `KMS_PASSWORD`

## 可选环境变量

- `KMS_SERVER`：默认 `https://kms.fineres.com`
- `KMS_SPACE`：默认 `DR`

## Python 依赖

最低要求（本 skill 的脚本直接依赖）：
- `requests`
- `lxml`

安装示例：
```bash
python3 -m pip install -U requests lxml
```

## 认证方式

当前实现使用 Confluence REST API 的 Basic Auth（用户名 + 密码）。

## 常见排错

优先自检（只读，不产生写操作）：
```bash
python3 scripts/kms_cli.py info
python3 scripts/kms_cli.py page get --id 360563
```

### 401 Unauthorized

常见原因：
- `KMS_USERNAME` / `KMS_PASSWORD` 错误或为空
- 账号被要求额外的 SSO / 二次验证（Basic Auth 不通过）

处理建议：
- 先确认环境变量是否正确注入（不要在命令里打印明文密码）
- 用 `kms_cli.py info` 验证是否能拿到当前用户信息

### 403 Forbidden

常见原因：
- 账号无权限访问目标空间/页面/附件
- 上传附件时触发 CSRF 或权限限制（本实现已带 `X-Atlassian-Token: no-check`，但权限不足仍会 403）

处理建议：
- 换一个你确定有权限的页面/空间测试 `page get`
- 若是附件相关，先 `attachment ls` 看是否能列出

### 404 Not Found

常见原因：
- `pageId` 写错 / 页面被删除
- Confluence 有时会对无权限的资源返回 404（看起来像“不存在”）

处理建议：
- 用浏览器打开 `kms_url` 或 `page get --id ...` 交叉验证
- 用 `search`（CQL）在目标空间查标题确认是否真的存在

### 429 Too Many Requests（限流）

常见原因：
- 短时间内对多个页面逐个拉取 storage/附件

处理建议：
- 优先用 `content search + expand=body.storage` 批量拉样本（`scripts/explore.py` 已按此策略实现）
- 降低并发/频率，减小 `--sample-pages`/`--limit`
- 本客户端已内置有限重试与退避，但 429 高频场景仍建议主动降速

### 证书/代理相关（TLS/Proxy）

现象：
- `CERTIFICATE_VERIFY_FAILED`、握手失败、连接被重置、公司代理导致访问异常

处理建议（按实际环境选择）：
- 代理：设置 `HTTPS_PROXY` / `HTTP_PROXY` / `NO_PROXY`
- 自定义 CA：设置 `REQUESTS_CA_BUNDLE` 指向 CA 文件
- 若你机器的 Python/SSL 环境较旧（例如 LibreSSL），可能会看到 urllib3 提示；本 skill 已尽量避免把该提示刷屏，但不影响正常请求

### 权限/字段缺失导致解析异常

现象：
- REST 返回的 JSON 缺少部分字段（例如 `body.storage` 为空、`_links.download` 不存在）

常见原因：
- expand 不被允许（权限/插件/配置）
- 访问的内容类型不是 page/attachment

处理建议：
- 先用 `--format json` 打印原始结构确认字段路径
- 逐步缩小 expand：例如先取 `space,version` 再取 `body.storage`
