"""轻量推荐引擎。

MVP 采用 **基于内容 + 热度** 的可解释打分，无需训练即可上线；
后续可平滑替换为协同过滤 / 向量召回 / LTR 排序模型，接口保持不变。

招聘要求中的 "recommendation engines" 在此落地，并预留了
SFT/RLHF 优化后的偏好模型接入点 (见 ``score_item`` 注释)。
"""

from __future__ import annotations

from .schemas import MenuItem


def score_item(item: MenuItem, prefs: list[str]) -> float:
    """对单个菜品按用户偏好打分。

    打分 = 标签命中数 * 10 + 热度 * 0.1。
    线上可在此叠加由 SFT/RLHF 得到的个性化偏好权重。
    """

    prefs_norm = [p.strip().lower() for p in prefs if p.strip()]
    haystack = " ".join([item.name, item.category, *item.tags]).lower()
    tag_hits = sum(1 for p in prefs_norm if p in haystack)
    return tag_hits * 10 + item.popularity * 0.1


def recommend(
    menu: list[MenuItem], prefs: list[str], top_k: int = 3
) -> list[MenuItem]:
    """返回 Top-K 推荐菜品 (按分数降序，分数相同按热度)。"""

    ranked = sorted(
        menu,
        key=lambda m: (score_item(m, prefs), m.popularity),
        reverse=True,
    )
    return ranked[:top_k]
