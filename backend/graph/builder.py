"""StateGraph 构建器."""

from __future__ import annotations

from typing import Optional

from langgraph.graph import END, StateGraph
from langgraph.checkpoint.base import BaseCheckpointSaver

from backend.graph.edges import compliance_check, should_ask_patient
from backend.graph.nodes import (
    attending_physician_node,
    compliance_review_node,
    input_rewrite_node,
    report_generation_node,
)
from backend.graph.state import GraphState


def build_graph(checkpointer: Optional[BaseCheckpointSaver] = None):
    """构建并返回编译后的 StateGraph."""
    workflow = StateGraph(GraphState)

    # 注册节点
    workflow.add_node("input_rewrite", input_rewrite_node)
    workflow.add_node("attending_physician", attending_physician_node)
    workflow.add_node("compliance_review", compliance_review_node)
    workflow.add_node("report_generation", report_generation_node)

    # 入口
    workflow.set_entry_point("input_rewrite")

    # input_rewrite -> attending_physician
    workflow.add_edge("input_rewrite", "attending_physician")

    # attending_physician -> 条件分支（追问 or 继续）
    workflow.add_conditional_edges(
        "attending_physician",
        should_ask_patient,
        {
            "ask": END,  # 有追问问题，暂停，等待用户回复
            "continue": "compliance_review",
        },
    )

    # compliance_review -> 条件分支（通过 or 回滚）
    workflow.add_conditional_edges(
        "compliance_review",
        compliance_check,
        {
            "pass": "report_generation",
            "fail": "attending_physician",  # 回滚到主治医生，附带 feedback
        },
    )

    # report_generation -> END
    workflow.add_edge("report_generation", END)

    return workflow.compile(checkpointer=checkpointer)
