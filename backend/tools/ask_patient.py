"""患者追问交互工具."""

from __future__ import annotations

from typing import List

from langchain_core.tools import tool

from backend.logger import logger


@tool
def ask_patient(questions: List[str]) -> dict:
    """当需要更多信息时，向患者提出追问问题.

    Args:
        questions: 需要向患者询问的问题列表（建议一次多问几个，提高问诊效率）

    Returns:
        {"status": "pending", "questions": List[str], "message": str}
    """
    logger.info(f"❓ ask_patient 被调用: {questions}")
    return {
        "status": "pending",
        "questions": questions,
        "message": "已向患者发起追问，等待回复后继续诊断。",
    }
