# MedAgentPro — 多智能体皮肤并发症问诊系统

基于 **LangChain + LangGraph + FastAPI + React** 的混合图调度多智能体智能问诊协作系统。用户输入症状（可带图片），系统自动完成输入改写、主治医生 ReAct 推理、合规审查、报告生成全流程，支持追问交互与条件回滚。

---

## 快速开始

### 环境要求
- Python >= 3.11
- Node.js >= 20
- uv >= 0.9

### 1. 克隆与配置

```bash
cd baseDocter
cp .env.example .env
# 编辑 .env 填入你的 LLM API KEY
```

### 2. 启动后端

```bash
uv sync
uv run python -m backend.main
```

后端默认运行在 http://localhost:8000，API 文档见 http://localhost:8000/docs

### 3. 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端默认运行在 http://localhost:5173

---

## 核心架构

```
用户输入 ──► 输入改写 Agent ──► 主治医生 Agent（ReAct + 工具）
                                      │
                    ┌─────────────────┼─────────────────┐
                    ▼                 ▼                 ▼
            classify_skin    retrieve_knowledge    ask_patient
                    │                 │                 │
                    └─────────────────┴─────────────────┘
                                      │
                         诊断完成 ──► 合规审查 Agent
                                            │
                               评分通过 ──► 报告生成 Agent
                               评分失败 ──┘（回滚主治医生）
```

### 四大 Agent 节点

| 节点 | 职责 |
|------|------|
| `input_rewrite` | 提取结构化 PatientProfile |
| `attending_physician` | ReAct 推理，自由调用工具 |
| `compliance_review` | 多维度合规评分，失败回滚 |
| `report_generation` | Markdown / JSON / HTML / PDF 报告 |

### 工具预留接口

- `classify_skin` — 皮肤病图像分类（待接入真实模型）
- `retrieve_knowledge` — LightRAG/Neo4j 知识检索（待接入真实服务）
- `ask_patient` — 患者追问交互

---

## 配置说明

### `.env` — 敏感配置

```env
PRIMARY_LLM_PROVIDER=openai
PRIMARY_LLM_MODEL=gpt-4o
PRIMARY_LLM_API_KEY=sk-xxx

FALLBACK_LLM_PROVIDER=openai
FALLBACK_LLM_MODEL=gpt-4o-mini
FALLBACK_LLM_API_KEY=sk-xxx
```

支持多层兜底：主 LLM 不可用自动切换 fallback，可配置第三层。

### `config.yaml` — 业务配置

- 合规评分维度与权重
- 诊断置信度阈值
- 报告模板参数
- Trace 日志开关

---

## 前端特性

- **三栏布局**：左侧对话、中间执行追踪（Kimi 风格时间线）、右侧报告预览
- **实时 SSE**：节点执行、工具调用、思考过程实时推送
- **追问交互**：Agent 主动提问，用户回答后继续诊断
- **多格式导出**：Markdown / JSON / HTML / PDF

---

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat` | 发起问诊 |
| POST | `/api/chat/resume` | 回答追问后恢复 |
| GET | `/api/chat/stream` | SSE 流式问诊 |
| GET | `/api/chat/resume/stream` | SSE 流式恢复 |
| GET | `/api/report/download` | 下载报告 |
| GET | `/api/health` | 健康检查 |

---

## 测试

```bash
uv run pytest tests/
```

---

## 日志

后端使用 `loguru`，控制台彩色输出 + 文件轮转。每条日志自动携带 `thread_id`，方便链路追踪。

```
19:42:01 | INFO     | backend.graph.runner:run:85 - [a1b2c3d4] 🚀 启动问诊流程 thread_id=a1b2c3d4-e5f6-...
19:42:02 | INFO     | backend.agents.base:run:72 - [a1b2c3d4] ▶️  节点启动: input_rewrite
19:42:03 | INFO     | backend.llm.manager:invoke:90 - [a1b2c3d4] 🤖 LLM 调用: model=gpt-4o purpose=input_rewrite
```

---

## 扩展指南

### 新增工具

1. 在 `backend/tools/` 下新建文件，使用 `@tool` 装饰器
2. 在 `backend/tools/registry.py` 中注册
3. 主治医生 Agent 自动发现新工具

### 接入真实图像分类

编辑 `backend/tools/classify_skin.py`，替换 mock 实现：

```python
@tool
async def classify_skin(image_base64: str) -> dict:
    # 调用你的模型服务
    result = await your_model_service.predict(image_base64)
    return result
```

### 接入 LightRAG/Neo4j

编辑 `backend/tools/retrieve_knowledge.py`：

```python
@tool
async def retrieve_knowledge(queries: List[str]) -> dict:
    # 调用 LightRAG 或 Neo4j 检索服务
    results = await lightrag.query(queries)
    return {"results": results, "source": "lightrag"}
```

---

## 许可

本项目仅供学术研究与学习交流使用。
