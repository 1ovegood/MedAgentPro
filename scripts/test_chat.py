#!/usr/bin/env python3
"""
MedAgentPro 测试输入脚本 —— 模拟完整问诊流程

用法:
    uv run python scripts/test_chat.py "我现在皮肤瘙痒红肿"
    uv run python scripts/test_chat.py "手心痒1天" --auto-answer "有脱皮,阵发性的,都没有,出汗变多了,无"

环境变量:
    API_BASE=http://localhost:8000
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.parse

# 将项目根目录加入路径
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)


def _sse_request(url: str):
    """简单 SSE 解析器."""
    try:
        import httpx
    except ImportError:
        print("❌ 请先安装 httpx: uv add httpx")
        sys.exit(1)

    with httpx.stream("GET", url, timeout=300) as response:
        response.raise_for_status()
        buffer = ""
        for chunk in response.iter_text():
            buffer += chunk
            while "\n\n" in buffer:
                block, buffer = buffer.split("\n\n", 1)
                event = "message"
                data = ""
                for line in block.split("\n"):
                    if line.startswith("event:"):
                        event = line[len("event:"):].strip()
                    elif line.startswith("data:"):
                        data = line[len("data:"):].strip()
                if data:
                    try:
                        yield event, json.loads(data)
                    except json.JSONDecodeError:
                        yield event, data


def run_chat(initial_message: str, auto_answer: str | None = None, api_base: str = "http://localhost:8000") -> None:
    """运行一次完整问诊流程."""
    print("=" * 70)
    print(f"🏥 MedAgentPro 测试问诊")
    print(f"📝 初始输入: {initial_message}")
    print("=" * 70)

    thread_id: str | None = None
    round_num = 0

    while True:
        round_num += 1
        print(f"\n--- 第 {round_num} 轮 ---")

        if thread_id is None:
            # 首次发起
            params = {"message": initial_message}
            url = f"{api_base}/api/chat/stream?{urllib.parse.urlencode(params)}"
        else:
            # 回答追问后继续
            if auto_answer:
                answer = auto_answer
                print(f"💬 自动回答: {answer}")
            else:
                answer = input("💬 请输入回答（或按 Enter 跳过）: ").strip()
                if not answer:
                    print("⏹️  跳过回答，结束")
                    return
            params = {"thread_id": thread_id, "answers": answer}
            url = f"{api_base}/api/chat/resume/stream?{urllib.parse.urlencode(params)}"

        print(f"🔗 请求: {url[:120]}...")

        pending_questions: list[str] | None = None
        report_markdown = ""
        status = ""
        node_count = 0
        tool_count = 0

        for event, data in _sse_request(url):
            if event == "status":
                status = data.get("status", "")
                if status == "awaiting_input" and "pending_questions" in data:
                    pending_questions = data["pending_questions"]
                if "thread_id" in data and thread_id is None:
                    thread_id = data["thread_id"]
                print(f"   [状态] {status} — {data.get('message', '')}")

            elif event == "node_trace":
                node_count += 1
                print(f"   [节点] {data['node_name']:20s} — {data['status']}")

            elif event == "tool_call":
                tool_count += 1
                ok = "✅" if data.get("success") else "❌"
                print(f"   [工具] {ok} {data['tool_name']:25s} ({data.get('duration_ms', 0):.0f}ms)")

            elif event == "report":
                report_markdown = data.get("markdown", "")
                print(f"   [报告] 已生成 ({len(report_markdown)} 字符)")

            elif event == "error":
                print(f"   [错误] {data}")
                return

        print(f"\n📊 本轮统计: {node_count} 个节点, {tool_count} 个工具调用")

        if status == "completed":
            print("\n" + "=" * 70)
            print("✅ 问诊完成!")
            print(f"🔗 thread_id: {thread_id}")
            print(f"📄 报告预览:\n{'-' * 40}")
            # 只打印报告前 800 字符
            preview = report_markdown[:800] + "..." if len(report_markdown) > 800 else report_markdown
            print(preview)
            print(f"\n💾 下载报告: {api_base}/api/report/download?thread_id={thread_id}&format=markdown")
            print("=" * 70)
            return

        if pending_questions:
            print(f"\n❓ 系统追问 ({len(pending_questions)} 个问题):")
            for i, q in enumerate(pending_questions, 1):
                print(f"   {i}. {q}")
            if not auto_answer and round_num >= 2:
                print("\n⚠️  已进行 2 轮追问，建议提供更多信息或按 Enter 结束")
        elif status != "processing":
            print(f"\n⚠️  流程状态: {status}，未收到追问也未完成")
            return


def main() -> int:
    parser = argparse.ArgumentParser(description="MedAgentPro 测试问诊脚本")
    parser.add_argument("message", help="患者初始症状描述")
    parser.add_argument("--auto-answer", "-a", help="自动回答追问（多个答案用逗号分隔）", default=None)
    parser.add_argument("--api-base", default=os.getenv("API_BASE", "http://localhost:8000"), help="API 基础地址")
    args = parser.parse_args()

    try:
        run_chat(args.message, args.auto_answer, args.api_base)
    except KeyboardInterrupt:
        print("\n\n🛑 已中断")
        return 130
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
