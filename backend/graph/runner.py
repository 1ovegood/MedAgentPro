"""图运行器 —— async invoke / checkpoint resume / SSE stream."""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import Any, AsyncGenerator, Callable, Dict, Optional

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import MemorySaver

from backend.config import get_biz_config
from backend.graph.builder import build_graph
from backend.graph.state import GraphState
from backend.logger import logger, set_trace_ctx
from backend.models import SSEEvent


class GraphRunner:
    """封装图执行逻辑，支持 SSE 流式输出."""

    def __init__(self):
        self.checkpointer = MemorySaver()
        self.graph = build_graph(checkpointer=self.checkpointer)

    def _create_initial_state(
        self,
        message: str,
        image_data: Optional[str] = None,
        thread_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        tid = thread_id or str(uuid.uuid4())
        return {
            "thread_id": tid,
            "patient_input": message,
            "image_data": image_data,
            "patient_profile": None,
            "diagnosis": None,
            "compliance_score": None,
            "compliance_feedback": None,
            "report": None,
            "chat_history": [HumanMessage(content=message)],
            "pending_questions": None,
            "tool_calls_log": [],
            "node_trace": [],
            "status": "processing",
            "extra": {},
            "skip_input_rewrite": False,
            "ask_count": 0,
        }

    async def run(
        self,
        message: str,
        image_data: Optional[str] = None,
        thread_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """同步执行图，返回最终状态."""
        state = self._create_initial_state(message, image_data, thread_id)
        tid = state["thread_id"]
        set_trace_ctx(tid)
        logger.info(f"🚀 启动问诊流程 thread_id={tid}")

        config = {"configurable": {"thread_id": tid}}
        result = await self.graph.ainvoke(state, config=config)
        return result

    async def stream(
        self,
        message: str,
        image_data: Optional[str] = None,
        thread_id: Optional[str] = None,
    ) -> AsyncGenerator[SSEEvent, None]:
        """流式执行图，每完成一个节点/工具调用就 yield SSEEvent."""
        state = self._create_initial_state(message, image_data, thread_id)
        tid = state["thread_id"]
        set_trace_ctx(tid)
        logger.info(f"🚀 启动流式问诊流程 thread_id={tid}")

        config = {"configurable": {"thread_id": tid}}

        yield SSEEvent(
            event="status",
            data={"status": "processing", "thread_id": tid, "message": "问诊开始"},
        )

        prev_trace_len = 0
        prev_tool_len = 0

        async for event in self.graph.astream(state, config=config, stream_mode="values"):
            # 检查新产生的 node_trace
            traces = event.get("node_trace", [])
            if len(traces) > prev_trace_len:
                for t in traces[prev_trace_len:]:
                    yield SSEEvent(
                        event="node_trace",
                        data={
                            "node_name": t.node_name,
                            "status": t.status,
                            "reasoning": t.reasoning,
                            "timestamp": t.start_time.isoformat(),
                        },
                    )
                prev_trace_len = len(traces)

            # 检查新产生的 tool_calls
            tools = event.get("tool_calls_log", [])
            if len(tools) > prev_tool_len:
                for tc in tools[prev_tool_len:]:
                    yield SSEEvent(
                        event="tool_call",
                        data={
                            "tool_name": tc.tool_name,
                            "inputs": tc.inputs,
                            "outputs": tc.outputs if isinstance(tc.outputs, (dict, list, str, int, float, bool, type(None))) else str(tc.outputs),
                            "duration_ms": tc.duration_ms,
                            "success": tc.success,
                        },
                    )
                prev_tool_len = len(tools)

            # 状态变化
            status = event.get("status", "processing")
            if status == "awaiting_input":
                yield SSEEvent(
                    event="status",
                    data={
                        "status": "awaiting_input",
                        "pending_questions": event.get("pending_questions", []),
                        "message": "等待患者回答追问",
                    },
                )
            elif status == "compliance_failed":
                yield SSEEvent(
                    event="status",
                    data={
                        "status": "compliance_failed",
                        "feedback": event.get("compliance_feedback", ""),
                        "message": "合规评分未通过，回滚修正中",
                    },
                )
            elif status == "completed":
                report = event.get("report")
                yield SSEEvent(
                    event="report",
                    data={
                        "status": "completed",
                        "markdown": report.markdown if report else "",
                        "thread_id": tid,
                    },
                )

        yield SSEEvent(
            event="status",
            data={"status": "completed", "thread_id": tid, "message": "问诊结束"},
        )

    async def resume(
        self,
        thread_id: str,
        answers: str,
    ) -> Dict[str, Any]:
        """用户回答追问后，从 checkpoint 恢复图执行."""
        set_trace_ctx(thread_id)
        logger.info(f"▶️  恢复问诊流程 thread_id={thread_id}")

        config = {"configurable": {"thread_id": thread_id}}

        # 读取当前状态
        current = await self.checkpointer.aget(config)
        if current is None:
            raise ValueError(f"未找到 thread_id={thread_id} 的 checkpoint")

        # 更新状态：追加用户回答到 chat_history，跳过 input_rewrite
        from langchain_core.messages import HumanMessage
        state_patch = {
            "patient_input": "",  # resume 时不重新改写输入
            "pending_questions": None,
            "status": "processing",
            "skip_input_rewrite": True,
            "chat_history": [HumanMessage(content=f"患者回答追问：{answers}")],
            "ask_count": (current.get("ask_count") or 0) + 1,
        }
        result = await self.graph.ainvoke(state_patch, config=config)
        return result

    async def resume_stream(
        self,
        thread_id: str,
        answers: str,
    ) -> AsyncGenerator[SSEEvent, None]:
        """恢复执行的流式版本."""
        set_trace_ctx(thread_id)
        logger.info(f"▶️  恢复流式问诊流程 thread_id={thread_id}")

        config = {"configurable": {"thread_id": thread_id}}

        # 读取当前 ask_count
        current = await self.checkpointer.aget(config)
        prev_ask_count = (current.get("ask_count") or 0) if current else 0

        from langchain_core.messages import HumanMessage
        state_patch = {
            "patient_input": "",
            "pending_questions": None,
            "status": "processing",
            "skip_input_rewrite": True,
            "chat_history": [HumanMessage(content=f"患者回答追问：{answers}")],
            "ask_count": prev_ask_count + 1,
        }

        yield SSEEvent(
            event="status",
            data={"status": "processing", "thread_id": thread_id, "message": "继续诊断"},
        )

        prev_trace_len = 0
        prev_tool_len = 0

        async for event in self.graph.astream(state_patch, config=config, stream_mode="values"):
            traces = event.get("node_trace", [])
            if len(traces) > prev_trace_len:
                for t in traces[prev_trace_len:]:
                    yield SSEEvent(
                        event="node_trace",
                        data={
                            "node_name": t.node_name,
                            "status": t.status,
                            "reasoning": t.reasoning,
                            "timestamp": t.start_time.isoformat(),
                        },
                    )
                prev_trace_len = len(traces)

            tools = event.get("tool_calls_log", [])
            if len(tools) > prev_tool_len:
                for tc in tools[prev_tool_len:]:
                    yield SSEEvent(
                        event="tool_call",
                        data={
                            "tool_name": tc.tool_name,
                            "inputs": tc.inputs,
                            "outputs": tc.outputs if isinstance(tc.outputs, (dict, list, str, int, float, bool, type(None))) else str(tc.outputs),
                            "duration_ms": tc.duration_ms,
                            "success": tc.success,
                        },
                    )
                prev_tool_len = len(tools)

            status = event.get("status", "processing")
            if status == "awaiting_input":
                yield SSEEvent(
                    event="status",
                    data={
                        "status": "awaiting_input",
                        "pending_questions": event.get("pending_questions", []),
                    },
                )
            elif status == "completed":
                report = event.get("report")
                yield SSEEvent(
                    event="report",
                    data={
                        "status": "completed",
                        "markdown": report.markdown if report else "",
                        "thread_id": thread_id,
                    },
                )

        yield SSEEvent(
            event="status",
            data={"status": "completed", "thread_id": thread_id, "message": "问诊结束"},
        )
