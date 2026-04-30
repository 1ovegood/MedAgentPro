"""输入改写节点 —— 提取结构化 PatientProfile."""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.messages import HumanMessage

from backend.agents.base import BaseAgent
from backend.config import get_biz_config
from backend.logger import log_node_end, log_node_start, logger, set_trace_ctx
from backend.models import NodeTrace, PatientProfile
from backend.graph.state import GraphState

_PROMPT_PATH = Path(__file__).parent.parent.parent / "agents" / "prompts" / "input_rewrite.j2"
_SYSTEM_PROMPT = _PROMPT_PATH.read_text(encoding="utf-8") if _PROMPT_PATH.exists() else ""


async def input_rewrite_node(state: GraphState) -> dict:
    """将用户输入改写为结构化 PatientProfile."""
    thread_id = state["thread_id"]
    set_trace_ctx(thread_id, node="input_rewrite")
    log_node_start("input_rewrite")

    # 如果是 resume 追问后的流程，跳过输入改写，保留已有 patient_profile
    if state.get("skip_input_rewrite"):
        logger.info("⏭️  input_rewrite 跳过（resume 模式）")
        trace = NodeTrace(node_name="input_rewrite", status="success", extra={"skipped": True})
        log_node_end("input_rewrite", status="success", note="skipped_resume")
        return {
            "node_trace": [trace],
            "status": "processing",
            "skip_input_rewrite": False,  # 重置，避免后续流程也跳过
        }

    user_input = state["patient_input"]
    image_data = state.get("image_data")

    # 构建输入：文本 + 图片信息
    content = f"患者输入：{user_input}\n是否提供图片：{'是' if image_data else '否'}"
    agent = BaseAgent(name="input_rewrite", system_prompt=_SYSTEM_PROMPT)

    try:
        result = await agent.run(content)
        raw = result["output"].content

        # 提取 JSON
        json_str = raw
        if "```json" in raw:
            json_str = raw.split("```json")[1].split("```")[0].strip()
        elif "```" in raw:
            json_str = raw.split("```")[1].split("```")[0].strip()

        data = json.loads(json_str)
        profile = PatientProfile(**data)

        trace = result.get("trace", NodeTrace(node_name="input_rewrite", status="success"))
        trace.status = "success"

        log_node_end("input_rewrite", status="success", profile=profile.model_dump(exclude_none=True))
        return {
            "patient_profile": profile,
            "node_trace": [trace],
            "status": "processing",
        }
    except Exception as e:
        logger.error(f"input_rewrite 失败: {e}")
        # 降级：构造最小 profile
        profile = PatientProfile(
            chief_complaint=user_input[:200],
            raw_input=user_input,
            image_available=bool(image_data),
        )
        trace = NodeTrace(node_name="input_rewrite", status="error", extra={"error": str(e)})
        return {
            "patient_profile": profile,
            "node_trace": [trace],
            "status": "processing",
        }
