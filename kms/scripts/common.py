#!/usr/bin/env python3
"""
KMS（Confluence）通用工具模块

约定：
- 仅使用环境变量登录：KMS_USERNAME / KMS_PASSWORD
- 默认服务器：https://kms.fineres.com
- 默认空间：DR
"""

from __future__ import annotations

import os
import sys
import warnings
from dataclasses import dataclass
from typing import Dict, Optional

warnings.filterwarnings(
    "ignore",
    message=r"urllib3 v2 only supports OpenSSL.*",
    category=Warning,
)

import requests  # noqa: E402
from requests.adapters import HTTPAdapter  # noqa: E402
from urllib3.util.retry import Retry  # noqa: E402


DEFAULT_KMS_SERVER = "https://kms.fineres.com"
DEFAULT_SPACE = "DR"


@dataclass(frozen=True)
class KmsAuth:
    """KMS 登录信息"""

    server: str
    username: str
    password: str


def _must_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        print(f"✗ 缺少环境变量: {name}", file=sys.stderr)
        raise SystemExit(2)
    return value


def load_auth() -> KmsAuth:
    """从环境变量加载 KMS 登录信息（不覆盖用户设置）"""
    server = os.environ.get("KMS_SERVER", DEFAULT_KMS_SERVER).rstrip("/")
    username = _must_env("KMS_USERNAME")
    password = _must_env("KMS_PASSWORD")
    return KmsAuth(server=server, username=username, password=password)


def default_space() -> str:
    """默认空间（可通过环境变量覆盖）"""
    return os.environ.get("KMS_SPACE", DEFAULT_SPACE)


def build_session(timeout_seconds: int = 30) -> requests.Session:
    """
    构造带重试的 requests Session

    说明：
    - Confluence/KMS 在短时间高频请求下可能出现连接被重置，增加重试更稳
    - timeout 由调用方在请求时传入，本函数只设置重试策略
    """
    session = requests.Session()
    retry = Retry(
        total=5,
        backoff_factor=0.4,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST", "PUT", "DELETE"],
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry, pool_connections=10, pool_maxsize=10)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({"User-Agent": "kms-skill/1.0"})
    session.timeout_seconds = timeout_seconds  # type: ignore[attr-defined]
    return session


def safe_json(resp: requests.Response) -> Dict:
    """尽量返回 json；否则以文本形式包一层"""
    try:
        return resp.json()
    except Exception:
        return {"_raw": resp.text}


def require_ok(resp: requests.Response, action: str) -> None:
    """统一错误输出"""
    if 200 <= resp.status_code < 300:
        return
    payload = safe_json(resp)
    message = payload.get("message") or payload.get("error") or payload.get("_raw") or ""
    message = str(message).strip().replace("\n", " ")
    print(f"✗ {action} 失败: HTTP {resp.status_code} {message}", file=sys.stderr)
    raise SystemExit(1)
