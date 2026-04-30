<div align="center">

# MedAgentPro

**多智能体皮肤并发症问诊系统**

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/)
[![Node.js](https://img.shields.io/badge/Node.js-20%2B-green)](https://nodejs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-20232A?logo=react&logoColor=61DAFB)](https://react.dev/)
[![LangGraph](https://img.shields.io/badge/🦜LangGraph-1C1C1C)](https://langchain-ai.github.io/langgraph/)
[![License](https://img.shields.io/badge/License-Academic%20Use-orange)](./LICENSE)

<p>
  <a href="./README.md">English</a>
</p>

</div>

---

## 简介

MedAgentPro 是一个基于 **LangChain + LangGraph + FastAPI + React** 的混合图调度多智能体智能问诊协作系统。

本系统的核心设计目标之一是**自由接入传统计算机视觉（CV）分类模型**，与大语言模型（LLM）协同工作。LLM 擅长语义推理与报告生成，但在皮肤病变的细粒度视觉判别上往往存在不足。MedAgentPro 通过预留标准化的图像分类工具接口，让已有的 CNN、Vision Transformer（ViT）或传统机器学习分类器能够无缝嵌入 Agent 工作流中，从而显著提升智能医疗场景下的诊断准确性。

用户输入症状（可附带图片），系统自动完成输入改写、主治医生 ReAct 推理、合规审查、报告生成等全流程，支持追问交互与条件回滚。

## 核心特性

- 🧠 **多智能体协作** — 输入改写、主治医生、合规审查、报告生成四大 Agent 节点串并联协作
- 🔁 **ReAct 推理循环** — 主治医生 Agent 可自由调用工具进行多轮推理
- 🛡️ **合规审查与回滚** — 多维度合规评分，未通过则自动回滚主治医生节点重新诊断
- 💬 **追问交互** — 信息不足时 Agent 主动提问，用户回答后从 checkpoint 恢复流程
- 📊 **实时 SSE 推送** — 节点执行、工具调用、思考过程实时推送到前端
- 📄 **多格式报告** — 支持 Markdown / JSON / HTML / PDF 导出
- 🖼️ **自由接入传统视觉模型** — 标准化的图像分类工具接口，可无缝集成 CNN、ViT 或传统机器学习分类器，弥补纯文本 LLM 在皮肤病变识别上的不足
- 🔌 **LLM 多层兜底** — 主 LLM 故障时自动切换 fallback，保障服务可用性

## 架构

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

## 快速开始

### 环境要求

- Python >= 3.11
- Node.js >= 20
- [uv](https://docs.astral.sh/uv/) >= 0.9

### 1. 克隆与配置

```bash
git clone https://github.com/yourusername/medagentpro.git
cd medagentpro
cp .env.example .env
# 编辑 .env 填入你的 LLM API KEY
```

### 2. 启动后端

```bash
uv sync
uv run python -m backend.main
```

后端默认运行在 `http://localhost:8000`，API 文档见 `http://localhost:8000/docs`。

### 3. 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端默认运行在 `http://localhost:5173`。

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

支持多层兜底：主 LLM 不可用时自动切换 fallback，可配置第三层。

### `config.yaml` — 业务配置

- 合规评分维度与权重（安全性 40%、证据充分性 35%、表述规范性 25%）
- 诊断置信度阈值
- 报告模板参数
- Trace 日志开关

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/chat` | 发起问诊 |
| `POST` | `/api/chat/resume` | 回答追问后恢复 |
| `GET`  | `/api/chat/stream` | SSE 流式问诊 |
| `GET`  | `/api/chat/resume/stream` | SSE 流式恢复 |
| `GET`  | `/api/report/download` | 下载报告 |
| `GET`  | `/api/health` | 健康检查 |

## 测试

```bash
uv run pytest tests/
```

## 项目结构

```
backend/
  main.py              FastAPI 入口
  config.py            Pydantic Settings + YAML 配置
  logger.py            loguru 日志
  models.py            Pydantic 共享模型
  api/                 REST 路由 & SSE 推送
  graph/               LangGraph 状态图构建与运行
  agents/              Agent 封装与 Prompt 模板
  tools/               工具注册中心
  llm/                 LLMManager（多供应商 + 兜底）
  report/              报告渲染器与模板
frontend/
  src/                 React + TypeScript 前端
```

## 日志

后端使用 `loguru`，支持控制台彩色输出与文件轮转（10MB 轮转，保留 7 天）。每条日志自动携带 `thread_id`，方便链路追踪。

```
19:42:01 | INFO     | backend.graph.runner:run:85 - [a1b2c3d4] 🚀 启动问诊流程
19:42:02 | INFO     | backend.agents.base:run:72 - [a1b2c3d4] ▶️  节点启动: input_rewrite
19:42:03 | INFO     | backend.llm.manager:invoke:90 - [a1b2c3d4] 🤖 LLM 调用: model=gpt-4o
```

## 扩展指南

### 新增工具

1. 在 `backend/tools/` 下新建文件，使用 `@tool` 装饰器
2. 在 `backend/tools/registry.py` 中注册
3. 主治医生 Agent 自动发现新工具

### 接入真实图像分类

编辑 `backend/tools/classify_skin.py`，替换 mock 实现即可。

### 接入知识检索

编辑 `backend/tools/retrieve_knowledge.py`，接入 LightRAG 或 Neo4j 检索服务。

## 许可

本项目仅供 **学术研究与学习交流** 使用。
