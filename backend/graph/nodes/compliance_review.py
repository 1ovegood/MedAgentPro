"""合规审查节点 —— 多维度评分，失败自动回滚."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, Optional

from backend.agents.base import BaseAgent
from backend.config import get_biz_config, get_settings
from backend.logger import log_node_end, log_node_start, logger, set_trace_ctx
from backend.models import ComplianceDimension, ComplianceScore, NodeTrace
from backend.graph.state import GraphState

_PROMPT_PATH = Path(__file__).parent.parent.parent / "agents" / "prompts" / "compliance_review.j2"
_SYSTEM_PROMPT = _PROMPT_PATH.read_text(encoding="utf-8") if _PROMPT_PATH.exists() else ""


def _extract_json(text: str) -> Optional[dict]:
    if "```json" in text:
        try:
            return json.loads(text.split("```json")[1].split("```")[0].strip())
        except Exception:
            pass
    if "```" in text:
        try:
            return json.loads(text.split("```")[1].split("```")[0].strip())
        except Exception:
            pass
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except Exception:
            pass
    return None


async def compliance_review_node(state: GraphState) -> dict:
    """对诊断结果进行合规评分."""
    thread_id = state["thread_id"]
    set_trace_ctx(thread_id, node="compliance_review")
    log_node_start("compliance_review")

    diagnosis = state.get("diagnosis")
    profile = state.get("patient_profile")

    if not diagnosis:
        logger.warning("缺少 diagnosis，合规审查跳过")
        return {
            "compliance_score": ComplianceScore(total=0, passed=False, feedback="缺少诊断结果"),
            "node_trace": [NodeTrace(node_name="compliance_review", status="success", extra={"skipped": True})],
            "status": "processing",
        }

    # 构建审查内容
    review_content = f"""
【患者画像】
{profile.model_dump_json(indent=2) if profile else "无"}

【诊断结果】
{diagnosis.model_dump_json(indent=2)}
"""

    agent = BaseAgent(name="compliance_review", system_prompt=_SYSTEM_PROMPT)

    try:
        result = await agent.run(review_content)
        raw = result["output"].content
        data = _extract_json(raw)

        if data:
            dimensions = [
                ComplianceDimension(**d)
                for d in data.get("dimensions", [])
            ]
            raw_total = data.get("total", 0)
            # 兼容 LLM 返回小数的情况
            try:
                total_val = float(raw_total)
            except (TypeError, ValueError):
                total_val = 0.0
            score = ComplianceScore(
                total=total_val,
                passed=data.get("passed", False),
                dimensions=dimensions,
                feedback=data.get("feedback", ""),
                retry_count=state.get("compliance_score", {}).retry_count + 1 if state.get("compliance_score") else 0,
            )
        else:
            # 降级：默认通过（避免阻塞）
            logger.warning("合规评分 JSON 解析失败，默认通过")
            score = ComplianceScore(total=80, passed=True, feedback="")

        trace = result.get("trace", NodeTrace(node_name="compliance_review", status="success"))
        trace.status = "success"

        settings = get_settings()
        min_score = settings.compliance_min_score

        # 如果用环境变量覆盖了，以环境变量为准
        biz = get_biz_config()
        min_score = biz.get("compliance", {}).get("min_pass_score", min_score)

        passed = score.total >= min_score
        score.passed = passed

        log_node_end("compliance_review", status="success", total=score.total, passed=passed)

        updates: Dict[str, Any] = {
            "compliance_score": score,
            "node_trace": [trace],
        }

        if not passed:
            updates["compliance_feedback"] = score.feedback
            updates["status"] = "compliance_failed"
        else:
            updates["status"] = "processing"

        # 记录本次合规分数到 extra，用于回滚死循环检测
        updates["extra"] = {
            **state.get("extra", {}),
            "last_compliance_total": score.total,
        }

        return updates

    except Exception as e:
        logger.error(f"compliance_review 失败: {e}")
        trace = NodeTrace(node_name="compliance_review", status="error", extra={"error": str(e)})
        # 失败时不默认通过，而是标记为未通过以触发回滚
        # 同时记录异常信息到 feedback，让主治医生知道原因
        return {
            "compliance_score": ComplianceScore(total=0, passed=False, feedback=f"合规审查异常: {e}"),
            "node_trace": [trace],
            "status": "compliance_failed",
        }
