# 环境配置指南

本文档说明如何配置 Jira Skill 的运行环境。

## 前提条件

1. Python 3.7 或更高版本
2. pip 包管理器
3. Jira 账号和密码
4. 网络访问权限

## 安装步骤

### 1. 安装 Python 依赖

```bash
pip install jira
```

### 2. 配置环境变量

Jira Skill 需要三个环境变量：

| 变量名 | 说明 | 是否必需 | 默认值 |
|--------|------|----------|--------|
| `JIRA_SERVER` | Jira 服务器地址 | 否 | `https://work.fineres.com/` |
| `JIRA_USERNAME` | Jira 用户名 | 是 | 无 |
| `JIRA_PASSWORD` | Jira 密码 | 是 | 无 |

### 配置方法

#### 方法 1: 临时配置（仅当前终端会话）

```bash
export JIRA_SERVER="https://work.fineres.com/"
export JIRA_USERNAME="your-username"
export JIRA_PASSWORD="your-password"
```

#### 方法 2: 永久配置（推荐）

**在 macOS/Linux 上：**

编辑 `~/.bashrc` 或 `~/.zshrc`：

```bash
# Jira 配置
export JIRA_SERVER="https://work.fineres.com/"
export JIRA_USERNAME="your-username"
export JIRA_PASSWORD="your-password"
```

然后重新加载配置：

```bash
source ~/.bashrc  # 或 source ~/.zshrc
```

**在 Windows 上：**

1. 打开"系统属性" > "高级" > "环境变量"
2. 在"用户变量"中添加：
   - `JIRA_SERVER` = `https://work.fineres.com/`
   - `JIRA_USERNAME` = `your-username`
   - `JIRA_PASSWORD` = `your-password`

#### 方法 3: 使用 .env 文件（可选）

创建 `.env` 文件：

```bash
JIRA_SERVER=https://work.fineres.com/
JIRA_USERNAME=your-username
JIRA_PASSWORD=your-password
```

然后在脚本中加载（需要安装 python-dotenv）：

```bash
pip install python-dotenv
```

## 验证配置

运行以下命令验证配置是否正确：

```bash
python scripts/info.py myself
```

如果配置正确，应该会显示当前用户信息：

```
当前用户信息:
================================================================================
用户名: your-username
显示名称: 你的名字
邮箱: your-email@company.com
时区: Asia/Shanghai
```

## 常见问题

### Q1: 提示"请设置 JIRA_USERNAME 和 JIRA_PASSWORD"

**原因**: 环境变量未设置或未生效

**解决方案**:
1. 检查环境变量是否正确设置
2. 重新加载配置文件
3. 或者使用命令行参数: `--username your-username --password your-password`

### Q2: 提示"✗ Jira 连接失败: 401"

**原因**: 用户名或密码错误

**解决方案**:
1. 检查用户名和密码是否正确
2. 确认密码中的特殊字符是否需要转义
3. 尝试在浏览器中登录验证

### Q3: 提示"✗ Jira 连接失败: Connection refused"

**原因**: 无法连接到 Jira 服务器

**解决方案**:
1. 检查 `JIRA_SERVER` 地址是否正确
2. 确认网络连接正常
3. 检查是否需要 VPN 或代理

### Q4: SSL 证书验证失败

**原因**: SSL 证书问题

**解决方案**:
如果是内部服务器使用自签名证书，可以在 `common.py` 中修改连接选项：

```python
jira = JIRA(
    server=server,
    basic_auth=(username, password),
    options={'verify': False}  # 关闭 SSL 验证（不推荐生产环境使用）
)
```

## 安全建议

1. **不要提交密码到代码库**: 确保 `.env` 文件在 `.gitignore` 中
2. **使用 API Token**: 如果 Jira 支持，使用 API Token 代替密码
3. **定期更换密码**: 定期更新 Jira 密码
4. **权限最小化**: 使用权限最小的账号

## 高级配置

### 使用 API Token（推荐）

某些 Jira 实例支持 API Token：

1. 登录 Jira
2. 进入 "个人设置" > "安全"
3. 创建 API Token
4. 使用 email 作为用户名，API Token 作为密码

```bash
export JIRA_USERNAME="your-email@company.com"
export JIRA_PASSWORD="your-api-token"
```

### 配置代理

如果需要通过代理访问：

```bash
export HTTP_PROXY="http://proxy.company.com:8080"
export HTTPS_PROXY="https://proxy.company.com:8080"
```

### 配置超时时间

修改 `common.py` 中的连接选项：

```python
options={
    'verify': True,
    'timeout': 30  # 30 秒超时
}
```

## 下一步

配置完成后，可以查看：
- [命令详细说明](commands.md) - 学习所有可用命令
- [使用示例](examples.md) - 查看实际使用案例
- [JQL 使用指南](jql-guide.md) - 学习 JQL 查询语法
