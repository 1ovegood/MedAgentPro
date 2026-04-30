"""SSE 状态流推送."""

from __future__ import annotations

import json
from typing import AsyncGenerator

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse

from backend.graph.runner import GraphRunner
from backend.logger import logger
from backend.models import ChatRequest, ChatResumeRequest, SSEEvent

router = APIRouter()
runner = GraphRunner()


def _sse_format(event: SSEEvent) -> str:
    return f"event: {event.event}\ndata: {json.dumps(event.data, ensure_ascii=False)}\n\n"


@router.get("/chat/stream")
async def chat_stream(
    message: str = Query(...),
    image_data: str = Query(default=""),
    thread_id: str = Query(default=""),
):
    """SSE 流式问诊."""
    async def event_generator() -> AsyncGenerator[str, None]:
        try:
            async for event in runner.stream(
                message=message,
                image_data=image_data or None,
                thread_id=thread_id or None,
            ):
                yield _sse_format(event)
        except Exception as e:
            logger.error(f"SSE stream 错误: {e}")
            yield _sse_format(SSEEvent(event="error", data={"message": str(e)}))

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/chat/resume/stream")
async def chat_resume_stream(
    thread_id: str = Query(...),
    answers: str = Query(...),
):
    """SSE 流式恢复问诊."""
    async def event_generator() -> AsyncGenerator[str, None]:
        try:
            async for event in runner.resume_stream(thread_id=thread_id, answers=answers):
                yield _sse_format(event)
        except Exception as e:
            logger.error(f"SSE resume stream 错误: {e}")
            yield _sse_format(SSEEvent(event="error", data={"message": str(e)}))

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
