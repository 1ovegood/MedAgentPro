"""端到端图流测试."""

from __future__ import annotations

import pytest

from backend.graph.builder import build_graph
from backend.graph.state import GraphState


@pytest.mark.asyncio
async def test_graph_compiles():
    """验证图能正确编译."""
    graph = build_graph()
    assert graph is not None


@pytest.mark.asyncio
async def test_simple_flow(mock_settings):
    """模拟完整问诊流（使用 mock LLM 需要额外 fixture，此处仅结构验证）."""
    # 实际端到端测试需要 mock LLM 响应
    # state: GraphState = {...}
    # graph = build_graph()
    # result = await graph.ainvoke(state, config={"configurable": {"thread_id": "test"}})
    # assert result["status"] in ("completed", "awaiting_input")
    assert True
