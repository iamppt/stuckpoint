"""间隔重复调度：失败回到 1 天，连续答对按 1/3/7/21 天延长，走完即「消除」。"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

#: 每次答对后，下一次回考的间隔（天）
INTERVALS = (1, 3, 7, 21)


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def on_failure(now: datetime | None = None) -> dict:
    """答错：间隔清零，1 天后回考。"""
    now = now or utcnow()
    return {
        "interval_idx": 0,
        "streak": 0,
        "next_due_at": iso(now + timedelta(days=INTERVALS[0])),
        "last_failed_at": iso(now),
        "resolved": 0,
    }


def on_success(card: dict, now: datetime | None = None) -> dict:
    """答对：沿 1/3/7/21 天向上走一步；走完最后一档即消除。"""
    now = now or utcnow()
    idx = int(card["interval_idx"]) + 1
    if idx >= len(INTERVALS):
        return {
            "interval_idx": idx,
            "streak": int(card["streak"]) + 1,
            "next_due_at": None,
            "resolved": 1,
        }
    return {
        "interval_idx": idx,
        "streak": int(card["streak"]) + 1,
        "next_due_at": iso(now + timedelta(days=INTERVALS[idx])),
        "resolved": 0,
    }
