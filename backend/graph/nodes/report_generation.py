"""报告生成节点 —— Markdown / JSON / HTML / PDF 多格式."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from backend.agents.base import BaseAgent
from backend.config import get_biz_config
from backend.logger import log_node_end, log_node_start, logger, set_trace_ctx
from backend.models import NodeTrace, Report
from backend.report.renderer import ReportRenderer
from backend.graph.state import GraphState

_PROMPT_PATH = Path(__file__).parent.parent.parent / "agents" / "prompts" / "report_generation.j2"
_SYSTEM_PROMPT = _PROMPT_PATH.read_text(encoding="utf-8") if _PROMPT_PATH.exists() else ""


async def report_generation_node(state: GraphState) -> dict:
    """生成多格式诊断报告."""
    thread_id = state["thread_id"]
    set_trace_ctx(thread_id, node="report_generation")
    log_node_start("report_generation")

    profile = state.get("patient_profile")
    diagnosis = state.get("diagnosis")
    compliance = state.get("compliance_score")

    if not diagnosis:
        logger.warning("缺少 diagnosis，生成空报告")
        report = Report(
            title="MedAgentPro 智能问诊报告",
            markdown="# 暂无诊断结果\n\n问诊过程中未生成有效诊断。",
        )
        return {
            "report": report,
            "node_trace": [NodeTrace(node_name="report_generation", status="success")],
            "status": "completed",
        }

    # 构建报告生成上下文
    context = f"""
【患者画像】
{profile.model_dump_json(indent=2) if profile else "无"}

【诊断结果】
{diagnosis.model_dump_json(indent=2)}

【合规评分】
总分: {compliance.total if compliance else 'N/A'} / 通过: {compliance.passed if compliance else 'N/A'}
"""

    agent = BaseAgent(name="report_generation", system_prompt=_SYSTEM_PROMPT)

    try:
        result = await agent.run(context)
        raw_md = result["output"].content

        # 清理可能的 markdown 代码块包裹
        if raw_md.startswith("```markdown"):
            raw_md = raw_md[len("```markdown"):].strip("`\n")
        elif raw_md.startswith("```"):
            raw_md = raw_md[len("```"):].strip("`\n")

        biz = get_biz_config()
        report_cfg = biz.get("report", {})
        footer = report_cfg.get("footer", "本报告由 AI 辅助生成，仅供参考，不作为最终医疗诊断依据。如有不适，请及时就医。")

        if footer not in raw_md:
            raw_md += f"\n\n---\n\n> {footer}"

        renderer = ReportRenderer()
        html = renderer.to_html(raw_md, title=report_cfg.get("title", "MedAgentPro 智能问诊报告"))

        report = Report(
            title=report_cfg.get("title", "MedAgentPro 智能问诊报告"),
            patient_profile=profile,
            diagnosis=diagnosis,
            compliance_score=compliance,
            markdown=raw_md,
            json_data={
                "patient_profile": profile.model_dump() if profile else {},
                "diagnosis": diagnosis.model_dump(),
                "compliance_score": compliance.model_dump() if compliance else {},
            },
            html=html,
        )

        trace = result.get("trace", NodeTrace(node_name="report_generation", status="success"))
        trace.status = "success"

        log_node_end("report_generation", status="success")

        return {
            "report": report,
            "node_trace": [trace],
            "status": "completed",
        }

    except Exception as e:
        logger.error(f"report_generation 失败: {e}")
        trace = NodeTrace(node_name="report_generation", status="error", extra={"error": str(e)})
        report = Report(
            markdown=f"# 报告生成失败\n\n错误: {e}",
        )
        return {
            "report": report,
            "node_trace": [trace],
            "status": "completed",
        }
