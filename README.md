<div align="center">

# MedAgentPro

**Multi-Agent Skin Complication Diagnosis System**

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/)
[![Node.js](https://img.shields.io/badge/Node.js-20%2B-green)](https://nodejs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-20232A?logo=react&logoColor=61DAFB)](https://react.dev/)
[![LangGraph](https://img.shields.io/badge/🦜LangGraph-1C1C1C)](https://langchain-ai.github.io/langgraph/)
[![License](https://img.shields.io/badge/License-Academic%20Use-orange)](./LICENSE)

<p>
  <a href="./README_ZH.md">简体中文</a>
</p>

</div>

---

## Introduction

MedAgentPro is a hybrid graph-scheduled multi-agent intelligent diagnosis collaboration system built on **LangChain + LangGraph + FastAPI + React**.

A core design goal of this system is to **freely integrate traditional computer vision (CV) classification models** alongside large language models (LLMs). While LLMs excel at semantic reasoning and report generation, they often lack fine-grained visual discrimination for dermatological lesions. MedAgentPro bridges this gap by reserving standardized tool interfaces for traditional CNNs, Vision Transformers (ViT), or classical machine learning classifiers. This allows domain-specific medical image models to work seamlessly within the agent workflow, significantly improving diagnostic accuracy in intelligent healthcare.

Users input symptoms (with optional images), and the system automatically completes the full workflow of input rewriting, attending physician ReAct reasoning, compliance review, and report generation — with support for follow-up interactions and conditional rollback.

## Core Features

- 🧠 **Multi-Agent Collaboration** — Four agent nodes (Input Rewrite, Attending Physician, Compliance Review, Report Generation) work in series and parallel
- 🔁 **ReAct Reasoning Loop** — The attending physician agent can freely invoke tools for multi-turn reasoning
- 🛡️ **Compliance Review & Rollback** — Multi-dimensional compliance scoring; automatic rollback to the attending physician node if the score is insufficient
- 💬 **Follow-up Interaction** — The agent proactively asks questions when information is insufficient; the workflow resumes from checkpoint after user response
- 📊 **Real-time SSE Streaming** — Node execution, tool calls, and reasoning steps are pushed to the frontend in real time
- 📄 **Multi-format Reports** — Export reports as Markdown / JSON / HTML / PDF
- 🖼️ **Free Integration of Traditional Vision Models** — Standardized image classification tool interfaces let you plug in any CNN, ViT, or classical ML classifier, compensating for the visual discrimination limits of pure-text LLMs
- 🔌 **LLM Multi-layer Fallback** — Automatically switches to fallback LLM when the primary LLM fails, ensuring service availability

## Architecture

```
User Input ──► Input Rewrite Agent ──► Attending Physician Agent (ReAct + Tools)
                                           │
                         ┌─────────────────┼─────────────────┐
                         ▼                 ▼                 ▼
                 classify_skin    retrieve_knowledge    ask_patient
                         │                 │                 │
                         └─────────────────┴─────────────────┘
                                           │
                              Diagnosis ──► Compliance Review Agent
                                                   │
                                    Pass ──► Report Generation Agent
                                    Fail ──┘ (Rollback Attending Physician)
```

## Quick Start

### Requirements

- Python >= 3.11
- Node.js >= 20
- [uv](https://docs.astral.sh/uv/) >= 0.9

### 1. Clone & Configure

```bash
git clone https://github.com/yourusername/medagentpro.git
cd medagentpro
cp .env.example .env
# Edit .env and fill in your LLM API KEY
```

### 2. Start Backend

```bash
uv sync
uv run python -m backend.main
```

The backend runs at `http://localhost:8000` by default. API docs are available at `http://localhost:8000/docs`.

### 3. Start Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend runs at `http://localhost:5173` by default.

## Configuration

### `.env` — Sensitive Config

```env
PRIMARY_LLM_PROVIDER=openai
PRIMARY_LLM_MODEL=gpt-4o
PRIMARY_LLM_API_KEY=sk-xxx

FALLBACK_LLM_PROVIDER=openai
FALLBACK_LLM_MODEL=gpt-4o-mini
FALLBACK_LLM_API_KEY=sk-xxx
```

Supports multi-layer fallback: automatically switches to fallback when the primary LLM is unavailable. A third layer can also be configured.

### `config.yaml` — Business Config

- Compliance scoring dimensions and weights (Safety 40%, Evidence Sufficiency 35%, Expression Standardization 25%)
- Diagnosis confidence threshold
- Report template parameters
- Trace logging switches

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/chat` | Start a diagnosis session |
| `POST` | `/api/chat/resume` | Resume after answering a follow-up question |
| `GET`  | `/api/chat/stream` | SSE streaming diagnosis |
| `GET`  | `/api/chat/resume/stream` | SSE streaming resume |
| `GET`  | `/api/report/download` | Download report |
| `GET`  | `/api/health` | Health check |

## Testing

```bash
uv run pytest tests/
```

## Project Structure

```
backend/
  main.py              FastAPI entry point
  config.py            Pydantic Settings + YAML config
  logger.py            loguru logging
  models.py            Pydantic shared models
  api/                 REST routes & SSE streaming
  graph/               LangGraph state graph builder & runner
  agents/              Agent wrappers & prompt templates
  tools/               Tool registry
  llm/                 LLMManager (multi-provider + fallback)
  report/              Report renderer & templates
frontend/
  src/                 React + TypeScript frontend
```

## Logging

The backend uses `loguru` with colored console output and file rotation (10MB rotation, 7-day retention). Every log entry carries a `thread_id` for distributed tracing.

```
19:42:01 | INFO     | backend.graph.runner:run:85 - [a1b2c3d4] 🚀 Start diagnosis thread_id=...
19:42:02 | INFO     | backend.agents.base:run:72 - [a1b2c3d4] ▶️  Node started: input_rewrite
19:42:03 | INFO     | backend.llm.manager:invoke:90 - [a1b2c3d4] 🤖 LLM call: model=gpt-4o
```

## Extension Guide

### Add a New Tool

1. Create a new file in `backend/tools/` using the `@tool` decorator
2. Register it in `backend/tools/registry.py`
3. The attending physician agent will auto-discover the new tool

### Integrate Real Image Classification

Edit `backend/tools/classify_skin.py` and replace the mock implementation.

### Integrate Knowledge Retrieval

Edit `backend/tools/retrieve_knowledge.py` to connect to LightRAG or Neo4j.

## License

This project is for **academic research and educational purposes only**.
