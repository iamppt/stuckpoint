"""卡点档案导出：Markdown（人看）与 CSV（Anki 直接导入）。"""
from __future__ import annotations

import csv
import io

from . import scheduler
from .store import ERROR_LABELS, Store


def _concept_names(store: Store) -> dict[str, str]:
    return {c["key"]: c["name"] for c in store.list_concepts()}


def cards_markdown(store: Store) -> str:
    now = scheduler.iso(scheduler.utcnow())
    names = _concept_names(store)
    cards = store.list_cards()
    open_cards = [c for c in cards if not c["resolved"]]
    done_cards = [c for c in cards if c["resolved"]]

    lines = ["# StuckPoint 卡点档案", "", f"导出时间：{now}", ""]
    lines.append(f"未消除卡点：{len(open_cards)} 个 · 已消除卡点：{len(done_cards)} 个")
    lines.append("")

    def block(card: dict) -> list[str]:
        label = ERROR_LABELS.get(card["error_kind"], card["error_kind"])
        name = names.get(card["concept_key"], card["concept_key"])
        out = [f"### {name} · {label}", ""]
        out.append(f"- 失败次数：{card['reps']} · 连续通过：{card['streak']} 次")
        if card["next_due_at"]:
            out.append(f"- 下次回考：{card['next_due_at']}")
        if card["last_failed_at"]:
            out.append(f"- 最近卡住：{card['last_failed_at']}")
        if card["question_id"]:
            out.append(f"- 最近卡住的题：`{card['question_id']}`")
        if card["note"]:
            out.append(f"- 最近报错：{card['note']}")
        out.append("")
        return out

    lines.append("## 未消除卡点")
    lines.append("")
    if open_cards:
        for c in open_cards:
            lines.extend(block(c))
    else:
        lines.append("（没有未消除的卡点）")
        lines.append("")

    lines.append("## 已消除卡点")
    lines.append("")
    if done_cards:
        for c in done_cards:
            lines.extend(block(c))
    else:
        lines.append("（还没有已消除的卡点）")
        lines.append("")

    return "\n".join(lines)


def cards_csv(store: Store) -> str:
    """Anki CSV 导入格式：Front,Back（两列，自动加引号）。"""
    names = _concept_names(store)
    buf = io.StringIO()
    writer = csv.writer(buf, quoting=csv.QUOTE_ALL)
    for card in store.list_cards():
        label = ERROR_LABELS.get(card["error_kind"], card["error_kind"])
        name = names.get(card["concept_key"], card["concept_key"])
        front = f"[{name} · {label}]\n{card['note'] or '你在这里卡过'}"
        state = "已消除" if card["resolved"] else (f"下次回考 {card['next_due_at']}" if card["next_due_at"] else "待回考")
        back = (
            f"状态：{state}\n"
            f"失败 {card['reps']} 次 · 连续通过 {card['streak']} 次\n"
            f"复习方式：回到 StuckPoint 再做一道「{name}」的变式题，全部用例（含隐藏用例）通过才算过。"
        )
        writer.writerow([front, back])
    return buf.getvalue()
