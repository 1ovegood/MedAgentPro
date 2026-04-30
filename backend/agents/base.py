"""BaseAgent —— LLM 调用封装 + trace 记录 + 工具绑定."""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from langchain_core.messages import BaseMessage, SystemMessage
from langchain_core.tools import BaseTool

from backend.llm import get_llm_manager
from backend.logger import log_node_end, log_node_start, logger
from backend.models import NodeTrace, ToolCallRecord


class BaseAgent:
    """通用 Agent 封装."""

    def __init__(
        self,
        name: str,
        system_prompt: str,
        tools: Optional[List[BaseTool]] = None,
    ):
        self.name = name
        self.system_prompt = system_prompt
        self.tools = tools or []
        self.trace: Optional[NodeTrace] = None

    def _build_messages(
        self, user_input: str, history: Optional[List[BaseMessage]] = None
    ) -> List[BaseMessage]:
        msgs: List[BaseMessage] = [SystemMessage(content=self.system_prompt)]
        if history:
            msgs.extend(history)
        msgs.append(SystemMessage(content=user_input))
        return msgs

    async def run(
        self,
        user_input: str,
        history: Optional[List[BaseMessage]] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """执行 Agent，返回 {"output": ..., "trace": NodeTrace}."""
        log_node_start(self.name)
        self.trace = NodeTrace(node_name=self.name, status="running")

        llm_mgr = get_llm_manager()
        messages = self._build_messages(user_input, history)

        try:
            llm_inst = await llm_mgr.get_healthy_llm(purpose=self.name)
            llm = llm_inst.llm
            if self.tools:
                llm = llm.bind_tools(self.tools)

            start = time.perf_counter()
            response = await llm.ainvoke(messages, **kwargs)
            duration_ms = (time.perf_counter() - start) * 1000

            # 记录 tool_calls（如果模型在响应中请求了工具）
            tool_calls: List[ToolCallRecord] = []
            if hasattr(response, "tool_calls") and response.tool_calls:
                for tc in response.tool_calls:
                    tool_calls.append(
                        ToolCallRecord(
                            tool_name=tc.get("name", "unknown"),
                            inputs=tc.get("args", {}),
                            outputs=None,
                            duration_ms=0.0,
                            success=True,
                        )
                    )

            self.trace.status = "success"
            self.trace.end_time = __import__("datetime").datetime.now()
            self.trace.tool_calls = tool_calls
            self.trace.reasoning = getattr(response, "content", "")

            log_node_end(self.name, status="success", duration_ms=f"{duration_ms:.0f}")
            return {"output": response, "trace": self.trace, "duration_ms": duration_ms}
        except Exception as e:
            self.trace.status = "error"
            self.trace.end_time = __import__("datetime").datetime.now()
            self.trace.extra["error"] = str(e)
            log_node_end(self.name, status="error", error=str(e))
            raise

    async def run_with_tools(
        self,
        user_input: str,
        history: Optional[List[BaseMessage]] = None,
        max_iterations: int = 5,
        halt_on_tools: Optional[List[str]] = None,
        start_step: int = 0,
    ) -> Dict[str, Any]:
        """ReAct 风格循环：LLM → 工具 → LLM → ... 直到无工具调用或达上限."""
        log_node_start(self.name, mode="react")
        self.trace = NodeTrace(node_name=self.name, status="running")
        all_tool_records: List[ToolCallRecord] = []

        llm_mgr = get_llm_manager()
        messages = self._build_messages(user_input, history)
        halt_tools = set(halt_on_tools or [])

        for i in range(max_iterations):
            step = start_step + i
            try:
                llm_inst = await llm_mgr.get_healthy_llm(purpose=f"{self.name}_step{step}")
                llm = llm_inst.llm.bind_tools(self.tools) if self.tools else llm_inst.llm

                response = await llm.ainvoke(messages)
                content = getattr(response, "content", "")

                # 记录思考过程
                if not hasattr(self.trace, "reasoning") or not self.trace.reasoning:
                    self.trace.reasoning = ""
                self.trace.reasoning += f"\n[Step {step}] {content}"

                # 检查是否有工具调用请求
                tool_calls = getattr(response, "tool_calls", []) or []
                if not tool_calls:
                    # 无工具调用，结束
                    self.trace.status = "success"
                    self.trace.tool_calls = all_tool_records
                    self.trace.end_time = __import__("datetime").datetime.now()
                    log_node_end(self.name, status="success", iterations=i + 1)
                    return {"output": response, "trace": self.trace, "messages": messages}

                # 执行工具
                for tc in tool_calls:
                    tool_name = tc.get("name", "")
                    tool_args = tc.get("args", {})
                    tool = next((t for t in self.tools if t.name == tool_name), None)
                    if tool is None:
                        logger.warning(f"工具未找到: {tool_name}")
                        continue

                    t0 = time.perf_counter()
                    try:
                        if asyncio.iscoroutinefunction(tool.ainvoke if hasattr(tool, "ainvoke") else tool._run):
                            tool_result = await tool.ainvoke(tool_args)
                        else:
                            tool_result = tool.invoke(tool_args)
                        success = True
                    except Exception as e:
                        tool_result = f"错误: {e}"
                        success = False
                        logger.error(f"工具执行失败 {tool_name}: {e}")
                    t1 = time.perf_counter()

                    record = ToolCallRecord(
                        tool_name=tool_name,
                        inputs=tool_args,
                        outputs=tool_result,
                        duration_ms=(t1 - t0) * 1000,
                        success=success,
                    )
                    all_tool_records.append(record)
                    logger.info(f"🔧 工具执行: {tool_name} | success={success} | 耗时={(t1-t0)*1000:.0f}ms")

                    # 如果是 halt 工具（如 ask_patient），停止 ReAct 循环
                    if tool_name in halt_tools and success:
                        self.trace.status = "success"
                        self.trace.tool_calls = all_tool_records
                        self.trace.end_time = __import__("datetime").datetime.now()
                        log_node_end(self.name, status="success", note=f"halted_by_{tool_name}")
                        return {
                            "output": response,
                            "trace": self.trace,
                            "messages": messages,
                            "halted": True,
                            "halt_tool": tool_name,
                            "step_count": step + 1,
                        }

                    # 将工具结果追加到 messages（LangChain 标准 ReAct 格式）
                    # 注意：使用"干净"的 AIMessage 排除 DeepSeek 等模型的 reasoning_content 干扰
                    from langchain_core.messages import AIMessage, ToolMessage
                    clean_response = AIMessage(
                        content=getattr(response, "content", "") or "",
                        tool_calls=getattr(response, "tool_calls", []),
                        id=getattr(response, "id", None),
                    )
                    messages.append(clean_response)
                    messages.append(
                        ToolMessage(content=str(tool_result), tool_call_id=tc.get("id", ""))
                    )

            except Exception as e:
                self.trace.status = "error"
                self.trace.extra["error"] = str(e)
                self.trace.end_time = __import__("datetime").datetime.now()
                log_node_end(self.name, status="error", error=str(e))
                raise

        # 达到最大迭代次数
        self.trace.status = "success"
        self.trace.tool_calls = all_tool_records
        self.trace.end_time = __import__("datetime").datetime.now()
        log_node_end(self.name, status="success", note="max_iterations_reached")
        return {"output": response, "trace": self.trace, "messages": messages, "step_count": max_iterations + start_step}
