"""命令行端到端演示。

运行: ``python -m scripts.demo`` (在项目根目录)。
默认使用离线 fake 模型 + 内存后端，无需任何 API Key。
"""

from __future__ import annotations

from app.agent import build_agent, run_chat
from app.config import get_settings

CONVERSATION = [
    "有什么招牌菜推荐吗？我喜欢吃辣的",
    "给我来一份宫保鸡丁 m1，桌号 T3",
    "帮我订个今晚19:00的位子，4个人",
    "菜单上有什么素菜？",
]


def main() -> None:
    agent = build_agent(get_settings())
    session = "demo-001"
    print("=== 畅拓餐饮 AI 助手 · 离线演示 ===\n")
    for turn in CONVERSATION:
        print(f"👤 用户: {turn}")
        resp = run_chat(agent, turn, session_id=session)
        for trace in resp.tool_calls:
            print(f"   🔧 调用 {trace.tool}{trace.args} -> {trace.result}")
        print(f"🤖 助手: {resp.reply}\n")


if __name__ == "__main__":
    main()
