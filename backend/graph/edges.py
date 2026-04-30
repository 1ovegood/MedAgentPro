"""条件边逻辑 —— 追问检测 / 合规回滚."""

from __future__ import annotations

from backend.config import get_biz_config
from backend.logger import logger
from backend.graph.state import GraphState


def should_ask_patient(state: GraphState) -> str:
    """检查是否有待追问问题.

    返回: "ask" 或 "continue"
    """
    pending = state.get("pending_questions")
    if pending and len(pending) > 0:
        logger.info(f"检测到待追问问题 ({len(pending)} 个)，暂停图执行")
        return "ask"
    return "continue"


def compliance_check(state: GraphState) -> str:
    """合规评分检查.

    返回: "pass" 或 "fail"
    """
    score = state.get("compliance_score")
    biz = get_biz_config()
    max_retry = biz.get("compliance", {}).get("max_retry", 2)

    if score is None:
        logger.warning("缺少 compliance_score，默认通过")
        return "pass"

    if score.passed:
        logger.info(f"合规评分通过: {score.total} 分")
        return "pass"

    if score.retry_count >= max_retry:
        logger.warning(f"合规评分未通过，但已达最大重试次数 ({max_retry})，强制通过")
        return "pass"

    # 如果分数与上次完全相同（诊断没改），不再无限回滚，强制通过
    prev_score = state.get("extra", {}).get("last_compliance_total")
    if prev_score is not None and abs(float(prev_score) - score.total) < 0.1:
        logger.warning(
            f"合规评分未通过但分数未改善（上次={prev_score}，本次={score.total}），"
            f"为避免死循环强制通过"
        )
        return "pass"

    logger.info(f"合规评分未通过: {score.total} 分，回滚到主治医生节点 (第 {score.retry_count} 次重试)")
    return "fail"
