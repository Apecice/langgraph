# 畅拓餐饮 SaaS × LangGraph 智能运营助手 (MVP)

> 一个可运行的最小可行产品 (MVP)，演示如何用 **LangGraph** 为畅拓科技的
> 餐饮 SaaS 平台构建对话式 AI 智能体，并与现有服务端 (Java/Go) 集成。

---

## 1. LangGraph 是什么 / 这个仓库做什么

本仓库是 [LangGraph](https://github.com/langchain-ai/langgraph) ——
LangChain 团队出品的**低层智能体编排框架**。它把"Agent"抽象为一张
**有状态的图 (StateGraph)**：节点是计算步骤 (调用 LLM、执行工具、人审等)，
边定义流转逻辑。相比简单的"prompt → 回复"，它的核心价值在于：

- **有状态 / 长时运行**：内置 checkpointer，可持久化多轮会话、断点续跑；
- **可控的循环与分支**：ReAct (推理-行动) 循环、条件路由、Map-Reduce；
- **人机协同 (HITL)**：可在关键步骤暂停等待人工确认；
- **生产级**：可部署为服务，配套可观测、流式输出、记忆等能力。

对应招聘 JD 中的「AI Agent 开发」「对话式 AI」「自动化 Agent」
「推荐引擎」，LangGraph 正是承载这些能力的编排底座。

## 2. 为什么这样接入畅拓 SaaS

JD 强调 **「服务端集成 (Java/Go)」**。本 MVP 的关键设计是
**把 AI 能力做成独立微服务，通过稳定的 REST 契约与畅拓后端解耦**：

```
┌─────────────┐   HTTP    ┌────────────────────────┐   HTTP    ┌──────────────────┐
│ 畅拓前端/小程序 │ ───────▶ │  AI 服务 (本项目, Python) │ ───────▶ │ 畅拓 SaaS 后端     │
│  收银/点餐终端  │          │  FastAPI + LangGraph    │          │  (Java / Go)     │
└─────────────┘  /chat    │  Agent + Tools + 推荐    │  /menu   │  菜单/订单/订座/会员 │
                          └────────────────────────┘  /orders  └──────────────────┘
                                                       /reservations
```

- AI 层不直接连数据库，而是通过 `SaasClient` 抽象调用畅拓既有业务 API；
- 畅拓后端无需改造，只要提供约定好的 REST 端点即可；
- 两侧可独立部署、独立扩容、独立灰度。

> 这是工程上最稳妥的 MVP 切入点：**用最小改造把 AI 嵌进现有系统**，
> 而不是重写业务逻辑。

## 3. 目录结构

```
restaurant-saas-agent/
├── app/
│   ├── config.py        # 环境配置 (LLM / 后端模式可切换)
│   ├── schemas.py       # 领域模型 + 对外 API 契约 (Pydantic)
│   ├── saas_client.py   # ★ 集成边界: 内存实现 / HTTP 实现
│   ├── recommender.py   # 推荐引擎 (内容+热度, 可平滑升级)
│   ├── tools.py         # 智能体工具: 查菜单/推荐/下单/查单/订座
│   ├── llm.py           # LLM 工厂 + 离线确定性模型 (无需 Key 即可跑)
│   ├── agent.py         # ★ LangGraph ReAct 智能体装配 (含 checkpointer)
│   ├── server.py        # AI 服务 (FastAPI, 供 Java/Go 调用)
│   └── mock_saas.py     # 模拟畅拓后端 (本地演示 http 模式)
├── tests/               # 工具 / 智能体 / API 三层测试
├── scripts/demo.py      # 命令行端到端演示
├── requirements.txt
└── .env.example
```

## 4. 快速开始

```bash
cd examples/restaurant-saas-agent
pip install -r requirements.txt

# 1) 命令行演示 (离线, 无需任何 API Key)
python -m scripts.demo

# 2) 跑测试
pytest -q

# 3) 启动 AI 服务
uvicorn app.server:app --reload --port 8000
# 调用:
curl -s localhost:8000/chat -H 'Content-Type: application/json' \
  -d '{"message":"推荐点辣的下饭菜","session_id":"u1"}'
```

### 切换到真实环境

| 目标 | 设置 |
|------|------|
| 用真实 Claude 模型 | `LLM_PROVIDER=anthropic` + `ANTHROPIC_API_KEY=...` (并安装 `langchain-anthropic`) |
| 接畅拓真实后端 | `SAAS_MODE=http` + `SAAS_BASE_URL=https://...` + `SAAS_API_KEY=...` |
| 本地体验 http 链路 | 先 `uvicorn app.mock_saas:app --port 9000`，再设 `SAAS_MODE=http SAAS_BASE_URL=http://localhost:9000` |

## 5. 新增/建议的技术栈

| 类别 | 选型 | 说明 |
|------|------|------|
| 智能体编排 | **LangGraph** | 有状态 ReAct 智能体、会话记忆、HITL |
| LLM | **Claude (Anthropic)** | 对话理解与工具调用；可插拔 |
| 服务框架 | **FastAPI + Uvicorn** | 对外 REST 服务，自动 OpenAPI 文档 |
| 数据契约 | **Pydantic v2** | 领域模型与 API 校验 |
| 集成客户端 | **httpx** | 调用畅拓 Java/Go 后端 |
| 测试 | **pytest** | 三层测试，离线可跑 |
| 推荐 | 内容+热度打分 (MVP) | 后续可升级向量召回 / LTR |

### MVP 之后的演进路线 (对应 JD)
- **SFT / RLHF**：收集真实点餐/客服对话，做意图与话术微调；在 `recommender.score_item`
  注入个性化偏好权重；用线上反馈做 RLHF 排序优化。
- **知识图谱 / RAG**：菜品、过敏原、套餐规则、门店知识库接入检索增强。
- **更多自动化 Agent**：排班、备货预测、智能催单、评价回复。
- **可观测与评测**：接入 LangSmith / 自建评测集，监控工具成功率与时延。
- **持久化记忆**：把 `MemorySaver` 换成 Postgres/Redis checkpointer (本仓库已内置)。

## 6. 设计取舍

- **离线优先**：内置 `FakeRestaurantChatModel` 与内存后端，使 MVP **零依赖密钥**
  即可演示与测试，降低评审与协作成本；一个环境变量即可切换到生产实现。
- **集成解耦**：`SaasClient` 抽象隔离 AI 与业务系统，符合"最小改造接入"原则。
- **可观测**：`/chat` 响应携带 `tool_calls` 轨迹 (调用参数 + 结果)，便于排障与审计。

> 注：当前使用 `langgraph.prebuilt.create_react_agent` (LangGraph 1.0 仍支持)。
> 后续可迁移到 `langchain.agents.create_agent`，业务代码无需改动。

迭代过程见 [`ITERATION_STAR.md`](./ITERATION_STAR.md)。
