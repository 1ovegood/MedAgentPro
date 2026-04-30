"""统一日志管理 —— loguru + trace 上下文注入."""

from __future__ import annotations

import sys
from contextvars import ContextVar
from typing import Any, Dict

from loguru import logger as _logger

# 线程安全的 trace 上下文
_trace_ctx: ContextVar[Dict[str, Any]] = ContextVar("trace_ctx", default={})


def get_trace_id() -> str:
    return _trace_ctx.get().get("thread_id", "")


def set_trace_ctx(thread_id: str, **extra: Any) -> None:
    _trace_ctx.set({"thread_id": thread_id, **extra})


def clear_trace_ctx() -> None:
    _trace_ctx.set({})


class TraceFilter:
    """自动为每条日志注入 thread_id 等上下文."""

    def __call__(self, record: dict) -> bool:
        ctx = _trace_ctx.get()
        record["extra"].update(ctx)
        return True


def _patch_record(record: dict) -> None:
    ctx = _trace_ctx.get()
    tid = ctx.get("thread_id", "")
    record["message"] = f"[{tid[:8] if tid else '--------'}] {record['message']}"


# 移除默认 handler，添加自定义
_logger.remove()
_logger.add(
    sys.stdout,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - {message}",
    level="DEBUG",
    filter=lambda record: TraceFilter()(record) or True,
)

# 文件日志
_logger.add(
    "logs/medagentpro.log",
    rotation="10 MB",
    retention="7 days",
    encoding="utf-8",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
)

logger = _logger


def log_node_start(node_name: str, **kwargs: Any) -> None:
    logger.info(f"▶️  节点启动: {node_name}")
    if kwargs:
        logger.debug(f"   参数: {kwargs}")


def log_node_end(node_name: str, status: str = "success", **kwargs: Any) -> None:
    emoji = "✅" if status == "success" else "❌"
    logger.info(f"{emoji} 节点结束: {node_name} [{status}]")
    if kwargs:
        logger.debug(f"   结果: {kwargs}")


def log_llm_call(model: str, purpose: str, fallback: bool = False) -> None:
    fb = " [兜底]" if fallback else ""
    logger.info(f"🤖 LLM 调用{fb}: model={model} purpose={purpose}")


def log_tool_call(tool_name: str, inputs: dict, outputs: Any, duration_ms: float) -> None:
    logger.info(f"🔧 工具调用: {tool_name} | 耗时={duration_ms:.0f}ms")
    logger.debug(f"   输入: {inputs}")
    logger.debug(f"   输出: {outputs}")
