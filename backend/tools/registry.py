"""工具注册中心 —— 新增工具只需在此注册，零侵入节点代码."""

from __future__ import annotations

from typing import List

from langchain_core.tools import BaseTool

from backend.tools.classify_skin import classify_skin
from backend.tools.retrieve_knowledge import retrieve_knowledge
from backend.tools.ask_patient import ask_patient


class ToolRegistry:
    """工具注册表."""

    _tools: List[BaseTool] = []

    @classmethod
    def initialize(cls) -> None:
        """注册所有工具."""
        cls._tools = [
            classify_skin,
            retrieve_knowledge,
            ask_patient,
        ]
        from backend.logger import logger
        logger.info(f"🔧 工具注册完成: {[t.name for t in cls._tools]}")

    @classmethod
    def get_all(cls) -> List[BaseTool]:
        if not cls._tools:
            cls.initialize()
        return cls._tools[:]

    @classmethod
    def get(cls, name: str) -> BaseTool | None:
        for t in cls.get_all():
            if t.name == name:
                return t
        return None
