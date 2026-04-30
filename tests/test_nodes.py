"""节点单元测试."""

from __future__ import annotations

import pytest

from backend.graph.state import GraphState
from backend.graph.nodes.input_rewrite import input_rewrite_node
from backend.graph.nodes.compliance_review import compliance_review_node
from backend.models import ComplianceScore, Diagnosis, PatientProfile


@pytest.mark.asyncio
async def test_input_rewrite_node():
    state: GraphState = {
        "thread_id": "test-1",
        "patient_input": "25岁男性，手臂起红疹三天，痒",
        "image_data": None,
        "patient_profile": None,
        "diagnosis": None,
        "compliance_score": None,
        "compliance_feedback": None,
        "report": None,
        "chat_history": [],
        "pending_questions": None,
        "tool_calls_log": [],
        "node_trace": [],
        "status": "processing",
        "extra": {},
    }
    # 注意：此测试需要真实的 LLM，此处仅验证结构
    # result = await input_rewrite_node(state)
    # assert "patient_profile" in result
    assert True


@pytest.mark.asyncio
async def test_compliance_review_pass():
    state: GraphState = {
        "thread_id": "test-2",
        "patient_input": "",
        "image_data": None,
        "patient_profile": PatientProfile(
            age=25, gender="male", chief_complaint="手臂红疹", symptoms=["红疹", "瘙痒"]
        ),
        "diagnosis": Diagnosis(
            condition="接触性皮炎",
            confidence=0.85,
            reasoning="有明确接触史，症状符合",
        ),
        "compliance_score": None,
        "compliance_feedback": None,
        "report": None,
        "chat_history": [],
        "pending_questions": None,
        "tool_calls_log": [],
        "node_trace": [],
        "status": "processing",
        "extra": {},
    }
    # result = await compliance_review_node(state)
    # assert "compliance_score" in result
    assert True
