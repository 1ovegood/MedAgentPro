"""REST API 路由."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse, PlainTextResponse

from backend.graph.runner import GraphRunner
from backend.logger import logger
from backend.models import ChatRequest, ChatResumeRequest
from backend.report.renderer import ReportRenderer

router = APIRouter()
runner = GraphRunner()


@router.post("/chat", response_model=Dict[str, Any])
async def chat(request: ChatRequest):
    """发起新的问诊."""
    try:
        result = await runner.run(
            message=request.message,
            image_data=request.image_data,
            thread_id=request.thread_id,
        )
        return {
            "thread_id": result["thread_id"],
            "status": result.get("status"),
            "pending_questions": result.get("pending_questions"),
            "diagnosis": result.get("diagnosis"),
            "report": result.get("report"),
            "node_trace": [
                {
                    "node_name": t.node_name,
                    "status": t.status,
                    "reasoning": t.reasoning,
                    "timestamp": t.start_time.isoformat(),
                }
                for t in result.get("node_trace", [])
            ],
            "tool_calls_log": [
                {
                    "tool_name": tc.tool_name,
                    "inputs": tc.inputs,
                    "outputs": tc.outputs if isinstance(tc.outputs, (dict, list, str, int, float, bool, type(None))) else str(tc.outputs),
                    "duration_ms": tc.duration_ms,
                    "success": tc.success,
                }
                for tc in result.get("tool_calls_log", [])
            ],
        }
    except Exception as e:
        logger.error(f"/chat 错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/resume", response_model=Dict[str, Any])
async def chat_resume(request: ChatResumeRequest):
    """回答追问后恢复问诊."""
    try:
        result = await runner.resume(
            thread_id=request.thread_id,
            answers=request.answers,
        )
        return {
            "thread_id": result["thread_id"],
            "status": result.get("status"),
            "pending_questions": result.get("pending_questions"),
            "diagnosis": result.get("diagnosis"),
            "report": result.get("report"),
            "node_trace": [
                {
                    "node_name": t.node_name,
                    "status": t.status,
                    "reasoning": t.reasoning,
                    "timestamp": t.start_time.isoformat(),
                }
                for t in result.get("node_trace", [])
            ],
            "tool_calls_log": [
                {
                    "tool_name": tc.tool_name,
                    "inputs": tc.inputs,
                    "outputs": tc.outputs if isinstance(tc.outputs, (dict, list, str, int, float, bool, type(None))) else str(tc.outputs),
                    "duration_ms": tc.duration_ms,
                    "success": tc.success,
                }
                for tc in result.get("tool_calls_log", [])
            ],
        }
    except Exception as e:
        logger.error(f"/chat/resume 错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/report/download")
async def download_report(
    thread_id: str = Query(...),
    format: str = Query("markdown", pattern="^(markdown|json|html|pdf)$"),
):
    """下载诊断报告."""
    try:
        # 从 checkpointer 读取状态
        config = {"configurable": {"thread_id": thread_id}}
        state = await runner.checkpointer.aget(config)
        if state is None:
            raise HTTPException(status_code=404, detail="未找到该问诊记录")

        report = state.get("report")
        if not report:
            raise HTTPException(status_code=404, detail="报告尚未生成")

        renderer = ReportRenderer()

        if format == "markdown":
            return PlainTextResponse(
                content=report.markdown,
                media_type="text/markdown",
                headers={"Content-Disposition": f'attachment; filename="report_{thread_id}.md"'},
            )
        elif format == "json":
            return PlainTextResponse(
                content=renderer.to_json(report.json_data),
                media_type="application/json",
                headers={"Content-Disposition": f'attachment; filename="report_{thread_id}.json"'},
            )
        elif format == "html":
            return PlainTextResponse(
                content=report.html,
                media_type="text/html",
                headers={"Content-Disposition": f'attachment; filename="report_{thread_id}.html"'},
            )
        elif format == "pdf":
            path = renderer.to_pdf(report.markdown, output_path=f"/tmp/report_{thread_id}.pdf")
            if path is None:
                raise HTTPException(status_code=503, detail="PDF 生成不可用（Windows 环境）")
            from fastapi.responses import FileResponse
            return FileResponse(path, media_type="application/pdf", filename=f"report_{thread_id}.pdf")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"/report/download 错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health():
    return {"status": "ok", "service": "medagentpro"}
