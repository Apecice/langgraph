"""LLM 工厂与离线确定性模型。

设计目标：让整个 MVP **无需任何 API Key 即可端到端跑通并通过测试**，
同时只需切换一个环境变量即可接入真实 Claude 模型。

* ``LLM_PROVIDER=fake``      -> ``FakeRestaurantChatModel`` (离线，规则路由)
* ``LLM_PROVIDER=anthropic`` -> 真实 Claude (需 ``ANTHROPIC_API_KEY``)
"""

from __future__ import annotations

import itertools
import re
from typing import Any, Optional, Sequence

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult

_TASTE_VOCAB = ["辣", "清淡", "下饭", "海鲜", "素", "健康", "汤", "招牌"]


class FakeRestaurantChatModel(BaseChatModel):
    """离线 ReAct 模型：用正则把自然语言路由到工具调用。

    它实现了 ``create_react_agent`` 所需的最小接口：``bind_tools`` 与
    ``_generate``。当上一条消息是工具结果 (``ToolMessage``) 时，直接把结果
    作为最终回复，从而结束 ReAct 循环。
    """

    _ids: Any = itertools.count(1)

    @property
    def _llm_type(self) -> str:
        return "fake-restaurant"

    def bind_tools(self, tools: Sequence[Any], **kwargs: Any) -> "FakeRestaurantChatModel":
        # 本离线模型采用硬编码意图路由，无需真实的工具 schema。
        return self

    def _next_call_id(self) -> str:
        return f"call_{next(self._ids)}"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: Optional[list[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        message = self._route(messages)
        return ChatResult(generations=[ChatGeneration(message=message)])

    def _route(self, messages: list[BaseMessage]) -> AIMessage:
        # 1) 已拿到工具结果 -> 直接作为最终自然语言回复，结束循环。
        if messages and isinstance(messages[-1], ToolMessage):
            return AIMessage(content=str(messages[-1].content))

        # 2) 取最近一条用户输入，按意图生成工具调用。
        user = ""
        for m in reversed(messages):
            if isinstance(m, HumanMessage):
                user = str(m.content)
                break

        name, args = self._plan(user)
        return AIMessage(
            content="",
            tool_calls=[{"name": name, "args": args, "id": self._next_call_id()}],
        )

    @staticmethod
    def _plan(text: str) -> tuple[str, dict]:
        """把一句话映射为 (工具名, 参数)。"""
        low = text.lower()

        if any(k in text for k in ("推荐", "建议", "吃点什么", "recommend")):
            prefs = [v for v in _TASTE_VOCAB if v in text]
            return "get_recommendations", {"preferences": ",".join(prefs)}

        if any(k in text for k in ("订座", "预订", "订位", "订桌", "订个", "位子", "reserve", "book")):
            size = re.search(r"(\d+)\s*(?:个)?\s*(?:位|人)", text)
            time = re.search(r"(\d{1,2}[:：]\d{2})", text)
            time_kw = next((t for t in ("今晚", "中午", "明天", "晚上") if t in text), "")
            return "make_reservation", {
                "name": "客人",
                "time": (time.group(1) if time else time_kw) or "今晚19:00",
                "party_size": int(size.group(1)) if size else 2,
            }

        if any(k in text for k in ("状态", "进度", "做好了", "status")):
            oid = re.search(r"\b(o\d+)\b", low)
            return "get_order_status", {"order_id": oid.group(1) if oid else "o1"}

        if any(k in text for k in ("下单", "点", "来一份", "来份", "我要", "order")):
            ids = re.findall(r"\b(m\d+)\b", low)
            table = re.search(r"\b([tT]\d+)\b", text)
            return "place_order", {
                "table": table.group(1).upper() if table else "T1",
                "item_ids": ",".join(ids) if ids else "m1",
                "quantities": "",
            }

        # 默认：菜单查询。提取一个候选关键词 (口味/品类词或去掉常见停用词)。
        kw = next((v for v in _TASTE_VOCAB if v in text), "")
        return "search_menu", {"keyword": kw}


def build_model(settings) -> BaseChatModel:
    """按配置返回聊天模型。"""

    if settings.llm_provider == "anthropic":
        try:
            from langchain_anthropic import ChatAnthropic
        except ImportError as exc:  # pragma: no cover - 取决于运行环境
            raise RuntimeError(
                "需要 anthropic 模型时请先安装: pip install langchain-anthropic，"
                "并设置环境变量 ANTHROPIC_API_KEY。"
            ) from exc
        return ChatAnthropic(model=settings.llm_model, temperature=0)

    return FakeRestaurantChatModel()
