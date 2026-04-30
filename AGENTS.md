# MedAgentPro — 开发者指南

> 本文件面向维护与扩展本系统的开发者。

---

## 项目结构速查

```
backend/
  main.py              FastAPI 入口
  config.py            Pydantic Settings（.env） + YAML 业务配置
  logger.py            loguru + trace 上下文
  models.py            Pydantic 共享模型
  api/
    routes.py          REST 路由
    sse.py             SSE 流推送
  graph/
    state.py           GraphState (TypedDict)
    builder.py         StateGraph 构建
    runner.py          图运行器（invoke / stream / resume）
    edges.py           条件边逻辑
    nodes/
      input_rewrite.py
      attending_physician.py
      compliance_review.py
      report_generation.py
  agents/
    base.py            BaseAgent（LLM 封装 + ReAct 循环）
    prompts/*.j2       Prompt 模板
  tools/
    registry.py        工具注册中心
    classify_skin.py   【预留】图像分类
    retrieve_knowledge.py 【预留】知识检索
    ask_patient.py     追问交互
  llm/
    manager.py         LLMManager（多供应商 + 兜底）
  report/
    renderer.py        报告渲染器
    templates/*.j2     HTML 模板
```

---

## 节点开发规范

### 添加新节点

1. 在 `backend/graph/nodes/` 下新建 `{node_name}.py`
2. 函数签名：`async def {node_name}_node(state: GraphState) -> dict:`
3. 返回值必须是 `GraphState` 的部分字段字典
4. 必须记录 `node_trace`
5. 在 `backend/graph/nodes/__init__.py` 导出
6. 在 `backend/graph/builder.py` 注册节点与边

### 节点模板

```python
async def my_node(state: GraphState) -> dict:
    thread_id = state["thread_id"]
    set_trace_ctx(thread_id, node="my_node")
    log_node_start("my_node")

    try:
        # 业务逻辑
        result = ...
        trace = NodeTrace(node_name="my_node", status="success")
        log_node_end("my_node", status="success")
        return {"field": result, "node_trace": [trace], "status": "processing"}
    except Exception as e:
        logger.error(f"my_node 失败: {e}")
        trace = NodeTrace(node_name="my_node", status="error", extra={"error": str(e)})
        return {"node_trace": [trace], "status": "processing"}
```

---

## Prompt 模板

Prompt 使用 Jinja2 语法，存放在 `backend/agents/prompts/*.j2`。

- 业务 prompt 与代码分离，方便调优
- 节点通过 `Path` 读取模板文件
- 模板更新无需重启（每次 invoke 重新读取）

---

## LLM 兜底机制

`LLMManager` 维护一个按优先级排序的 LLM 实例列表：

1. 调用 `get_healthy_llm()` 获取第一个通过健康检查的实例
2. 调用 `invoke()` 自动遍历列表，失败时切换下一级
3. 健康检查缓存 30 秒，避免频繁探测

扩展新供应商：在 `LLMInstance._build()` 中添加 `elif cfg.provider == "xxx":`

---

## 追问与 Checkpoint 恢复

LangGraph 使用 `MemorySaver` 作为 checkpointer：

- 当 `ask_patient` 被调用，`should_ask_patient` 条件边路由到 `END`
- 图执行暂停，状态保存在 checkpoint
- 前端收到 `status: awaiting_input`，展示问题
- 用户回答后，前端调用 `/chat/resume` 或 SSE resume
- `runner.resume()` 从 checkpoint 恢复，传入更新后的 state

---

## 调试

- 设置 `config.yaml -> trace.log_llm_raw: true` 可记录原始 LLM 输入输出
- 日志文件：`logs/medagentpro.log`（10MB 轮转，保留 7 天）
- 所有日志前缀包含 `thread_id` 前 8 位，便于 grep

---

## 前端组件

```
src/
  App.tsx              三栏布局 + 状态管理
  api.ts               HTTP 封装
  hooks/useSSE.ts      SSE 连接管理
  components/
    ChatPanel.tsx      对话面板
    AgentTrace.tsx     Kimi 风格时间线
    ToolCallCard.tsx   工具调用折叠卡片
    ReportPanel.tsx    Markdown 报告预览
    StatusBadge.tsx    状态徽章
```

前端状态通过 `useSSE` 接收后端推送事件，自动追加到 `traces` / `toolCalls` / `report`。
