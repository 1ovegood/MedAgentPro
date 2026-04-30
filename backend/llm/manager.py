"""LLMManager —— 多供应商初始化 + 健康检查 + 自动兜底 + 按用途选模型."""

from __future__ import annotations

import time
from functools import lru_cache
from typing import Any, Dict, List, Optional

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI

from backend.config import LLMConfig, get_settings
from backend.logger import log_llm_call, logger


class LLMInstance:
    """包装单个 LLM，带健康状态缓存."""

    def __init__(self, config: LLMConfig, priority: int = 0):
        self.config = config
        self.priority = priority
        self._llm: Optional[BaseChatModel] = None
        self._healthy: Optional[bool] = None
        self._last_check: float = 0
        self._check_interval: float = 30.0  # 健康检查缓存 30s

    def _build(self) -> BaseChatModel:
        cfg = self.config
        if cfg.provider == "openai":
            return ChatOpenAI(
                model=cfg.model,
                api_key=cfg.api_key,
                base_url=cfg.base_url,
                timeout=cfg.timeout,
                max_retries=1,
                temperature=0.3,
            )
        # 可扩展 azure_openai / 本地 ollama 等
        raise ValueError(f"Unsupported provider: {cfg.provider}")

    @property
    def llm(self) -> BaseChatModel:
        if self._llm is None:
            self._llm = self._build()
        return self._llm

    async def check_health(self) -> bool:
        now = time.time()
        if self._healthy is not None and (now - self._last_check) < self._check_interval:
            return self._healthy
        try:
            # 轻量健康检查：发送一个简单请求
            await self.llm.ainvoke("hi")
            self._healthy = True
        except Exception as e:
            logger.warning(f"LLM 健康检查失败 ({self.config.model}): {e}")
            self._healthy = False
        self._last_check = now
        return self._healthy


# 哪些 purpose 使用 pro 模型（高性能）
_PRO_PURPOSES = {"attending_physician", "default"}


def _is_pro_purpose(purpose: str) -> bool:
    """判断 purpose 是否应使用 pro 模型链."""
    return any(p in purpose for p in _PRO_PURPOSES)


class LLMManager:
    """管理 LLM 实例链，自动兜底，按用途选择 pro/fast 模型."""

    def __init__(self):
        self._pro_instances: List[LLMInstance] = []
        self._fast_instances: List[LLMInstance] = []
        self._init_chains()

    def _init_chains(self) -> None:
        settings = get_settings()
        # Pro 链
        for idx, cfg in enumerate(settings.llm_chain()):
            if cfg.api_key:
                self._pro_instances.append(LLMInstance(cfg, priority=idx))
            else:
                logger.warning(f"Pro LLM {cfg.model} 缺少 API_KEY，已跳过")
        # Fast 链
        for idx, cfg in enumerate(settings.fast_llm_chain()):
            if cfg.api_key:
                self._fast_instances.append(LLMInstance(cfg, priority=idx))
            else:
                logger.warning(f"Fast LLM {cfg.model} 缺少 API_KEY，已跳过")

    def _get_chain(self, purpose: str) -> List[LLMInstance]:
        if _is_pro_purpose(purpose):
            return self._pro_instances
        return self._fast_instances

    async def get_healthy_llm(self, purpose: str = "default") -> LLMInstance:
        """获取第一个健康的 LLM，如果主 LLM 不健康则自动切换."""
        chain = self._get_chain(purpose)
        model_type = "pro" if _is_pro_purpose(purpose) else "fast"
        for inst in chain:
            if await inst.check_health():
                is_fallback = inst.priority > 0
                log_llm_call(inst.config.model, purpose, fallback=is_fallback)
                return inst
        # fast 模型不可用时回退到 pro 链兜底
        if not _is_pro_purpose(purpose) and self._pro_instances:
            logger.warning(f"Fast LLM 不可用，回退到 Pro LLM 兜底 (purpose={purpose})")
            for inst in self._pro_instances:
                if await inst.check_health():
                    log_llm_call(inst.config.model, purpose, fallback=True)
                    return inst
        raise RuntimeError(f"所有 LLM 实例均不可用 (purpose={purpose}, type={model_type})")

    async def invoke(self, purpose: str, messages: List[Any], **kwargs: Any) -> Any:
        """带兜底的 LLM 调用."""
        errors: List[str] = []
        chain = self._get_chain(purpose)
        for inst in chain:
            try:
                if not await inst.check_health():
                    continue
                is_fallback = inst.priority > 0
                log_llm_call(inst.config.model, purpose, fallback=is_fallback)
                return await inst.llm.ainvoke(messages, **kwargs)
            except Exception as e:
                errors.append(f"{inst.config.model}: {e}")
                logger.warning(f"LLM 调用失败，尝试下一级兜底: {e}")
        raise RuntimeError(f"所有 LLM 调用均失败: {'; '.join(errors)}")


@lru_cache
def get_llm_manager() -> LLMManager:
    return LLMManager()
