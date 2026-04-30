"""Pytest 共享配置."""

from __future__ import annotations

import pytest


@pytest.fixture
def mock_settings(monkeypatch):
    """Mock 环境变量."""
    monkeypatch.setenv("PRIMARY_LLM_PROVIDER", "openai")
    monkeypatch.setenv("PRIMARY_LLM_MODEL", "gpt-4o-mini")
    monkeypatch.setenv("PRIMARY_LLM_API_KEY", "sk-test")
    monkeypatch.setenv("FALLBACK_LLM_PROVIDER", "openai")
    monkeypatch.setenv("FALLBACK_LLM_MODEL", "gpt-4o-mini")
    monkeypatch.setenv("FALLBACK_LLM_API_KEY", "sk-test-fallback")
