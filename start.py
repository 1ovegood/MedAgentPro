#!/usr/bin/env python3
"""MedAgentPro 一键启动脚本 —— 同时启动后端和前端，Ctrl+C 优雅退出."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.absolute()
BACKEND_PORT = 8000
FRONTEND_PORT = 5173


def _venv_python() -> Path:
    """返回虚拟环境中的 Python 解释器路径."""
    if sys.platform == "win32":
        return PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
    return PROJECT_ROOT / ".venv" / "bin" / "python"


def _kill_proc(proc: subprocess.Popen, name: str) -> None:
    """终止子进程."""
    if proc.poll() is not None:
        return
    try:
        if sys.platform == "win32":
            proc.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        proc.kill()
        proc.wait()
    print(f"  ✅ {name} 已停止 (PID {proc.pid})")


def main() -> int:
    print("=" * 60)
    print("🏥 MedAgentPro 一键启动")
    print("=" * 60)

    venv_py = _venv_python()
    if not venv_py.exists():
        print(f"❌ 未找到虚拟环境解释器: {venv_py}")
        print("   请先运行: uv sync")
        return 1

    # 检查前端依赖
    node_modules = PROJECT_ROOT / "frontend" / "node_modules"
    if not node_modules.exists():
        print("⚠️  前端依赖未安装，请先运行: cd frontend && npm install")
        return 1

    # 启动后端
    print(f"\n▶️  启动后端  → http://localhost:{BACKEND_PORT}")
    backend = subprocess.Popen(
        [str(venv_py), "-m", "backend.main"],
        cwd=str(PROJECT_ROOT),
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0,
    )

    # 等待后端就绪
    print("   等待后端就绪...", end="", flush=True)
    time.sleep(2)
    print(" OK")

    # 启动前端
    npm_cmd = "npm.cmd" if sys.platform == "win32" else "npm"
    print(f"\n▶️  启动前端  → http://localhost:{FRONTEND_PORT}")
    frontend = subprocess.Popen(
        [npm_cmd, "run", "dev"],
        cwd=str(PROJECT_ROOT / "frontend"),
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0,
    )

    print("\n" + "=" * 60)
    print("🚀 MedAgentPro 已启动!")
    print(f"   📄 API 文档: http://localhost:{BACKEND_PORT}/docs")
    print(f"   💬 前端页面: http://localhost:{FRONTEND_PORT}")
    print("\n   按 Ctrl+C 停止所有服务")
    print("=" * 60 + "\n")

    # 监控进程
    try:
        while True:
            time.sleep(1)
            if backend.poll() is not None:
                print("\n⚠️  后端进程意外退出")
                break
            if frontend.poll() is not None:
                print("\n⚠️  前端进程意外退出")
                break
    except KeyboardInterrupt:
        print("\n\n🛑 收到中断信号，正在停止服务...")
    finally:
        _kill_proc(frontend, "前端")
        _kill_proc(backend, "后端")
        print("\n👋 MedAgentPro 已退出\n")

    return 0


if __name__ == "__main__":
    import signal
    sys.exit(main())
