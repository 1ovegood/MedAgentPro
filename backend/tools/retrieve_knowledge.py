"""医学知识库检索工具 —— 【预留接口，适配 LightRAG/Neo4j】"""

from __future__ import annotations

from typing import List

from langchain_core.tools import tool

from backend.logger import logger


@tool
def retrieve_knowledge(queries: List[str]) -> dict:
    """从医学知识库检索相关文献与诊疗指南.

    Args:
        queries: 检索查询语句列表（建议 1-3 条，覆盖症状、病因、治疗）

    Returns:
        {"results": List[dict], "source": str}
    """
    # TODO: 接入 LightRAG 或 Neo4j 检索服务
    logger.info(f"📚 retrieve_knowledge 被调用（当前为 MOCK）: queries={queries}")
    return {
        "results": [
            {
                "title": f"关于 '{q}' 的检索结果（MOCK）",
                "content": "请接入 LightRAG/Neo4j 服务以获取真实检索结果。",
                "score": 0.95,
            }
            for q in queries
        ],
        "source": "mock",
    }
