"""Pydantic 共享模型."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class PatientProfile(BaseModel):
    """结构化患者画像."""

    age: Optional[int] = None
    gender: Optional[str] = None
    chief_complaint: str = ""  # 主诉
    symptoms: List[str] = Field(default_factory=list)
    duration: Optional[str] = None  # 病程
    history: List[str] = Field(default_factory=list)  # 既往史
    allergies: List[str] = Field(default_factory=list)
    medications: List[str] = Field(default_factory=list)
    image_available: bool = False
    raw_input: str = ""  # 原始输入


class Diagnosis(BaseModel):
    """诊断结果."""

    condition: str = ""  # 病症名称
    confidence: float = Field(0.0, ge=0.0, le=1.0)
    reasoning: str = ""  # 诊断依据与推理过程
    differential: List[str] = Field(default_factory=list)  # 鉴别诊断
    recommendations: List[str] = Field(default_factory=list)  # 建议
    red_flags: List[str] = Field(default_factory=list)  # 警示信号
    skin_class_result: Optional[str] = None  # 图像分类结果


class ComplianceDimension(BaseModel):
    """合规评分维度."""

    name: str
    label: str
    score: int = Field(0, ge=0, le=100)
    comment: str = ""


class ComplianceScore(BaseModel):
    """合规评分结果."""

    total: float = Field(0.0, ge=0.0, le=100.0)
    passed: bool = False
    dimensions: List[ComplianceDimension] = Field(default_factory=list)
    feedback: str = ""  # 评审意见（失败时回滚用）
    retry_count: int = 0


class ToolCallRecord(BaseModel):
    """工具调用日志."""

    tool_name: str
    inputs: Dict[str, Any]
    outputs: Any
    duration_ms: float
    success: bool
    timestamp: datetime = Field(default_factory=datetime.now)


class NodeTrace(BaseModel):
    """节点执行轨迹."""

    node_name: str
    status: str  # running / success / error
    start_time: datetime = Field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    reasoning: Optional[str] = None  # LLM 思考过程
    tool_calls: List[ToolCallRecord] = Field(default_factory=list)
    extra: Dict[str, Any] = Field(default_factory=dict)


class Report(BaseModel):
    """诊断报告."""

    title: str = "MedAgentPro 智能问诊报告"
    generated_at: datetime = Field(default_factory=datetime.now)
    patient_profile: Optional[PatientProfile] = None
    diagnosis: Optional[Diagnosis] = None
    compliance_score: Optional[ComplianceScore] = None
    markdown: str = ""
    json_data: Dict[str, Any] = Field(default_factory=dict)
    html: str = ""


class ChatMessage(BaseModel):
    """前端对话消息."""

    role: str  # user / assistant / system / tool
    content: str
    image_data: Optional[str] = None  # base64
    timestamp: datetime = Field(default_factory=datetime.now)
    pending_questions: Optional[List[str]] = None


class ChatRequest(BaseModel):
    """用户发起问诊请求."""

    message: str
    image_data: Optional[str] = None  # base64
    thread_id: Optional[str] = None


class ChatResumeRequest(BaseModel):
    """用户回答追问后恢复图执行."""

    thread_id: str
    answers: str  # 用户对追问的回答


class SSEEvent(BaseModel):
    """SSE 事件."""

    event: str  # status / node_trace / tool_call / report / error
    data: Dict[str, Any]
