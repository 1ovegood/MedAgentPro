"""LLMManager 测试."""

from __future__ import annotations

import pytest

from backend.llm.manager import LLMManager


@pytest.mark.asyncio
async def test_llm_manager_chain(mock_settings):
    mgr = LLMManager()
    pro_chain = mgr._pro_instances
    fast_chain = mgr._fast_instances
    assert len(pro_chain) >= 1
    assert pro_chain[0].config.model == "gpt-4o-mini"
    assert len(fast_chain) >= 1
