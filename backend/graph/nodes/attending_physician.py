"""主治医生节点 —— ReAct 推理，支持工具调用."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from backend.agents.base import BaseAgent
from backend.config import get_biz_config
from backend.logger import log_node_end, log_node_start, logger, set_trace_ctx
from backend.models import Diagnosis, NodeTrace, ToolCallRecord
from backend.tools.registry import ToolRegistry
from backend.graph.state import GraphState

_PROMPT_PATH = Path(__file__).parent.parent.parent / "agents" / "prompts" / "attending_physician.j2"
_SYSTEM_PROMPT = _PROMPT_PATH.read_text(encoding="utf-8") if _PROMPT_PATH.exists() else ""


def _extract_json(text: str) -> Optional[dict]:
    """从文本中提取 JSON 对象."""
    # 尝试 ```json ... ```
    if "```json" in text:
        try:
            return json.loads(text.split("```json")[1].split("```")[0].strip())
        except Exception:
            pass
    # 尝试 ``` ... ```
    if "```" in text:
        try:
            return json.loads(text.split("```")[1].split("```")[0].strip())
        except Exception:
            pass
    # 尝试匹配 { ... }
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except Exception:
            pass
    return None


def _build_context(state: GraphState) -> str:
    """构建主治医生所需的上下文."""
    profile = state.get("patient_profile")
    compliance_fb = state.get("compliance_feedback")
    image_data = state.get("image_data")

    lines: List[str] = []
    # 合规反馈放在最前面，加醒目标识，强制要求修正
    if compliance_fb:
        lines.append(
            f"【⚠️ 重要 — 合规审查反馈】\n"
            f"上次诊断未通过评审，原因如下。\n"
            f"你必须根据以下意见修改诊断结论、推理依据或建议内容，不可重复相同结论：\n"
            f"{compliance_fb}\n"
            f"【/合规反馈】"
        )
    if profile:
        lines.append(f"【患者画像】{profile.model_dump_json(indent=2)}")
    if image_data:
        lines.append("【图片信息】患者已上传皮肤图片，base64 数据可用（如需查看可在工具中传递）")

    return "\n\n".join(lines)


async def attending_physician_node(state: GraphState) -> dict:
    """主治医生 ReAct 节点."""
    thread_id = state["thread_id"]
    set_trace_ctx(thread_id, node="attending_physician")
    log_node_start("attending_physician")

    tools = ToolRegistry.get_all()
    agent = BaseAgent(name="attending_physician", system_prompt=_SYSTEM_PROMPT, tools=tools)

    context = _build_context(state)
    user_msg = f"请根据以下信息开始诊断：\n\n{context}"

    # 合并历史消息
    history = state.get("chat_history", [])

    try:
        # 恢复追问时，从上次 step 继续计数
        prev_step = state.get("extra", {}).get("physician_step_count", 0)
        result = await agent.run_with_tools(
            user_msg,
            history=history,
            max_iterations=5,
            halt_on_tools=["ask_patient"],
            start_step=prev_step,
        )
        output_msg = result["output"]
        trace: NodeTrace = result["trace"]
        halted = result.get("halted", False)
        halt_tool = result.get("halt_tool", "")
        step_count = result.get("step_count", prev_step + 5)

        content = output_msg.content if hasattr(output_msg, "content") else str(output_msg)

        # 解析诊断 JSON
        diag_data = _extract_json(content)
        diagnosis: Optional[Diagnosis] = None
        pending_questions: Optional[List[str]] = None

        if diag_data:
            try:
                diagnosis = Diagnosis(**diag_data)
            except Exception as e:
                logger.warning(f"诊断 JSON 解析失败，尝试降级: {e}")
                diagnosis = Diagnosis(
                    condition=diag_data.get("condition", ""),
                    confidence=diag_data.get("confidence", 0.0),
                    reasoning=diag_data.get("reasoning", content[:1000]),
                    differential=diag_data.get("differential", []),
                    recommendations=diag_data.get("recommendations", []),
                    red_flags=diag_data.get("red_flags", []),
                )
        else:
            # 未提取到 JSON，视为诊断未完成，可能需要追问
            logger.info("未提取到诊断 JSON，将内容作为中间推理")
            diagnosis = Diagnosis(reasoning=content[:2000], confidence=0.0)

        # 检查是否有 ask_patient 工具被调用（从 halt 或 trace.tool_calls 中）
        if halted and halt_tool == "ask_patient":
            # 从最后一次工具调用中提取问题
            if trace.tool_calls:
                last_tc = trace.tool_calls[-1]
                outputs = last_tc.outputs
                if isinstance(outputs, dict):
                    pending_questions = outputs.get("questions", [])
            logger.info(f"🛑 主治医生因 ask_patient 暂停，等待用户输入")
        else:
            # 兜底：也扫描所有 tool_calls
            for tc in trace.tool_calls or []:
                if tc.tool_name == "ask_patient" and tc.success:
                    outputs = tc.outputs
                    if isinstance(outputs, dict):
                        pending_questions = outputs.get("questions", [])

        # 如果 confidence 过低也触发追问（兜底），但限制追问次数
        ask_count = state.get("ask_count", 0)
        max_ask = 2  # 最多追问 2 轮
        biz = get_biz_config()
        min_conf = biz.get("diagnosis", {}).get("min_confidence", 0.75)
        if diagnosis and diagnosis.confidence < min_conf and not pending_questions and ask_count < max_ask:
            pending_questions = ["能否补充一下症状出现的时间和发展过程？", "是否有过敏史或家族遗传病史？", "目前是否在使用任何药物？"]
            trace.tool_calls.append(
                ToolCallRecord(
                    tool_name="ask_patient",
                    inputs={"questions": pending_questions},
                    outputs={"status": "auto_triggered"},
                    duration_ms=0.0,
                    success=True,
                )
            )
            logger.info(f"🔄 诊断置信度不足，自动触发追问（第 {ask_count + 1}/{max_ask} 轮）")

        trace.status = "success"
        log_node_end("attending_physician", status="success", diagnosis=diagnosis.model_dump(exclude_none=True) if diagnosis else None)

        updates: Dict[str, Any] = {
            "diagnosis": diagnosis,
            "node_trace": [trace],
            "tool_calls_log": trace.tool_calls,
            "chat_history": [
                HumanMessage(content=user_msg),
                AIMessage(content=content),
            ],
            "extra": {
                **state.get("extra", {}),
                "physician_step_count": step_count,
            },
        }

        if pending_questions:
            updates["pending_questions"] = pending_questions
            updates["status"] = "awaiting_input"
        else:
            updates["status"] = "processing"

        return updates

    except Exception as e:
        logger.error(f"attending_physician 失败: {e}")
        trace = NodeTrace(node_name="attending_physician", status="error", extra={"error": str(e)})
        return {
            "diagnosis": Diagnosis(reasoning=f"诊断过程中出现错误: {e}", confidence=0.0),
            "node_trace": [trace],
            "status": "processing",
        }
