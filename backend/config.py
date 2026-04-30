"""全局配置管理 —— Pydantic Settings + YAML 业务配置."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

import yaml
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMConfig(BaseSettings):
    """单个 LLM 实例配置."""

    provider: str = "openai"
    model: str = "gpt-4o"
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    timeout: int = 60


class Settings(BaseSettings):
    """环境变量配置（敏感信息）."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM 多层兜底
    primary_llm_provider: str = "openai"
    primary_llm_model: str = "gpt-4o"
    primary_llm_api_key: Optional[str] = None
    primary_llm_base_url: Optional[str] = None

    fallback_llm_provider: str = "openai"
    fallback_llm_model: str = "gpt-4o-mini"
    fallback_llm_api_key: Optional[str] = None
    fallback_llm_base_url: Optional[str] = None

    tertiary_llm_provider: Optional[str] = None
    tertiary_llm_model: Optional[str] = None
    tertiary_llm_api_key: Optional[str] = None
    tertiary_llm_base_url: Optional[str] = None

    # 低成本模型（input_rewrite / compliance_review / report_generation 等用）
    fast_llm_provider: str = "openai"
    fast_llm_model: str = "gpt-4o-mini"
    fast_llm_api_key: Optional[str] = None
    fast_llm_base_url: Optional[str] = None

    llm_timeout: int = 60

    # 应用
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    cors_origins: str = "http://localhost:5173"

    # 图像
    max_image_size_mb: int = 5
    image_compress_max_width: int = 1080

    # 合规
    compliance_min_score: int = 75

    @field_validator("cors_origins")
    @classmethod
    def _parse_cors(cls, v: str) -> str:
        return v

    def cors_list(self) -> List[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

    def llm_chain(self) -> List[LLMConfig]:
        """返回按优先级排序的 LLM 配置列表（主治医生等核心节点用）."""
        chain = [
            LLMConfig(
                provider=self.primary_llm_provider,
                model=self.primary_llm_model,
                api_key=self.primary_llm_api_key,
                base_url=self.primary_llm_base_url,
                timeout=self.llm_timeout,
            ),
            LLMConfig(
                provider=self.fallback_llm_provider,
                model=self.fallback_llm_model,
                api_key=self.fallback_llm_api_key,
                base_url=self.fallback_llm_base_url,
                timeout=self.llm_timeout,
            ),
        ]
        if self.tertiary_llm_provider and self.tertiary_llm_model:
            chain.append(
                LLMConfig(
                    provider=self.tertiary_llm_provider,
                    model=self.tertiary_llm_model,
                    api_key=self.tertiary_llm_api_key,
                    base_url=self.tertiary_llm_base_url,
                    timeout=self.llm_timeout,
                )
            )
        return chain

    def fast_llm_chain(self) -> List[LLMConfig]:
        """返回低成本 LLM 配置列表（非核心节点用）."""
        # fast 模型如果没有单独配置 key，复用主模型的 key
        api_key = self.fast_llm_api_key or self.primary_llm_api_key
        base_url = self.fast_llm_base_url or self.primary_llm_base_url
        return [
            LLMConfig(
                provider=self.fast_llm_provider,
                model=self.fast_llm_model,
                api_key=api_key,
                base_url=base_url,
                timeout=self.llm_timeout,
            ),
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()


# ---------------------------------------------------------------------------
# YAML 业务配置（非敏感）
# ---------------------------------------------------------------------------

_YAML_PATH = Path(__file__).parent.parent / "config.yaml"
_biz_config: dict | None = None


def get_biz_config() -> dict:
    global _biz_config
    if _biz_config is None:
        if _YAML_PATH.exists():
            with open(_YAML_PATH, "r", encoding="utf-8") as f:
                _biz_config = yaml.safe_load(f) or {}
        else:
            _biz_config = {}
    return _biz_config
