"""LangGraph 全局状态定义."""

from __future__ import annotations

from operator import add
from typing import Annotated, Any, Dict, List, Optional

from langchain_core.messages import BaseMessage
from typing_extensions import TypedDict

from backend.models import (
    ComplianceScore,
    Diagnosis,
    NodeTrace,
    PatientProfile,
    Report,
    ToolCallRecord,
)


class GraphState(TypedDict):
    """图全局状态 —— 所有节点共享."""

    thread_id: str
    patient_input: str  # 当前轮次用户输入
    image_data: Optional[str]  # base64 图片
    patient_profile: Optional[PatientProfile]
    diagnosis: Optional[Diagnosis]
    compliance_score: Optional[ComplianceScore]
    compliance_feedback: Optional[str]
    report: Optional[Report]
    chat_history: Annotated[List[BaseMessage], add]  # 自动累加消息
    pending_questions: Optional[List[str]]  # 待追问问题列表
    tool_calls_log: Annotated[List[ToolCallRecord], add]
    node_trace: Annotated[List[NodeTrace], add]
    status: str  # processing / awaiting_input / compliance_failed / completed
    extra: Dict[str, Any]  # 扩展字段，用于节点间传递临时数据
    skip_input_rewrite: bool  # resume 时跳过输入改写
    ask_count: int  # 已追问次数，防止无限追问
