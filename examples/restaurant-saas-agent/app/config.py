"""运行时配置。

所有可调项均可通过环境变量覆盖，方便在畅拓 SaaS 的不同部署环境
(本地 / 测试 / 生产) 间切换，而无需改动代码。
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """集中式配置。

    Attributes:
        llm_provider: ``"fake"`` (离线确定性模型，无需 API Key) 或
            ``"anthropic"`` (调用真实 Claude 模型)。
        llm_model: 真实模型 ID，仅当 provider 为 anthropic 时生效。
        saas_mode: ``"memory"`` (内置内存实现，便于演示/测试) 或
            ``"http"`` (调用畅拓真实 SaaS 后端)。
        saas_base_url: 畅拓 SaaS 后端基础 URL (http 模式生效)。
        saas_api_key: 调用畅拓后端的鉴权 Token。
        request_timeout: 调用后端的超时时间 (秒)。
    """

    llm_provider: str = os.getenv("LLM_PROVIDER", "fake")
    llm_model: str = os.getenv("LLM_MODEL", "claude-sonnet-4-6")
    saas_mode: str = os.getenv("SAAS_MODE", "memory")
    saas_base_url: str = os.getenv("SAAS_BASE_URL", "http://localhost:9000")
    saas_api_key: str = os.getenv("SAAS_API_KEY", "")
    request_timeout: float = float(os.getenv("SAAS_TIMEOUT", "10"))


def get_settings() -> Settings:
    """读取当前环境配置 (每次读取，方便测试时打补丁)。"""

    return Settings()
