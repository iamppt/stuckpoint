"""SQLite 存储层：概念、题目、尝试记录、卡点卡片、设置。"""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

from . import scheduler

SCHEMA = """
CREATE TABLE IF NOT EXISTS concepts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    stage INTEGER NOT NULL DEFAULT 1,
    is_project INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS questions (
    id TEXT PRIMARY KEY,
    concept_key TEXT NOT NULL,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    prompt TEXT NOT NULL,
    starter_code TEXT NOT NULL,
    tests TEXT NOT NULL,
    hints TEXT NOT NULL,
    answer_code TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'seed',
    lang TEXT NOT NULL DEFAULT 'python',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id TEXT NOT NULL,
    concept_key TEXT NOT NULL,
    code TEXT NOT NULL,
    status TEXT NOT NULL,
    error_kind TEXT,
    message TEXT,
    hint_level INTEGER NOT NULL DEFAULT 0,
    passed_cases INTEGER NOT NULL DEFAULT 0,
    total_cases INTEGER NOT NULL DEFAULT 0,
    duration_ms INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    concept_key TEXT NOT NULL,
    error_kind TEXT NOT NULL,
    question_id TEXT,
    note TEXT NOT NULL DEFAULT '',
    reps INTEGER NOT NULL DEFAULT 0,
    streak INTEGER NOT NULL DEFAULT 0,
    interval_idx INTEGER NOT NULL DEFAULT 0,
    resolved INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    last_failed_at TEXT,
    next_due_at TEXT,
    UNIQUE(concept_key, error_kind)
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""

#: 通过多少道同概念的不同题目，才算这个概念的「掌握线」
MASTERY_PASSED_QUESTIONS = 3

ERROR_KINDS = ("syntax", "runtime", "wrong_value", "timeout")

ERROR_LABELS = {
    "syntax": "语法错误",
    "runtime": "运行时异常",
    "wrong_value": "结果不对",
    "timeout": "超时",
}


class Store:
    def __init__(self, db_path: str | Path):
        self.path = str(db_path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(self.path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.executescript(SCHEMA)
            self._migrate()
            self._conn.commit()

    def _migrate(self) -> None:
        """给旧库补列（v0.1 → v0.2：questions.lang / concepts.is_project）。"""
        qcols = {r["name"] for r in self._conn.execute("PRAGMA table_info(questions)")}
        if "lang" not in qcols:
            self._conn.execute("ALTER TABLE questions ADD COLUMN lang TEXT NOT NULL DEFAULT 'python'")
        ccols = {r["name"] for r in self._conn.execute("PRAGMA table_info(concepts)")}
        if "is_project" not in ccols:
            self._conn.execute("ALTER TABLE concepts ADD COLUMN is_project INTEGER NOT NULL DEFAULT 0")

    # ---------- 基础 ----------
    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def _q(self, sql: str, args: tuple = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(sql, args).fetchall()

    def _one(self, sql: str, args: tuple = ()) -> sqlite3.Row | None:
        with self._lock:
            return self._conn.execute(sql, args).fetchone()

    def _x(self, sql: str, args: tuple = ()) -> int:
        with self._lock:
            cur = self._conn.execute(sql, args)
            self._conn.commit()
            return cur.lastrowid

    # ---------- 概念 ----------
    def upsert_concept(self, key: str, name: str, summary: str, stage: int = 1, is_project: int = 0) -> None:
        self._x(
            "INSERT INTO concepts(key, name, summary, stage, is_project) VALUES (?,?,?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET name=excluded.name, summary=excluded.summary, stage=excluded.stage, is_project=excluded.is_project",
            (key, name, summary, stage, int(bool(is_project))),
        )

    def get_concept(self, key: str) -> dict | None:
        row = self._one("SELECT * FROM concepts WHERE key=?", (key,))
        return dict(row) if row else None

    def list_concepts(self) -> list[dict]:
        return [dict(r) for r in self._q("SELECT * FROM concepts ORDER BY stage, id")]

    # ---------- 题目 ----------
    def upsert_question(self, q: dict[str, Any]) -> None:
        self._x(
            "INSERT INTO questions(id, concept_key, kind, title, prompt, starter_code, tests, hints, answer_code, source, lang, created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET concept_key=excluded.concept_key, kind=excluded.kind, title=excluded.title, "
            "prompt=excluded.prompt, starter_code=excluded.starter_code, tests=excluded.tests, hints=excluded.hints, "
            "answer_code=excluded.answer_code, source=excluded.source, lang=excluded.lang",
            (
                q["id"],
                q["concept_key"],
                q["kind"],
                q["title"],
                q["prompt"],
                q["starter_code"],
                json.dumps(q["tests"], ensure_ascii=False),
                json.dumps(q["hints"], ensure_ascii=False),
                q["answer_code"],
                q.get("source", "seed"),
                q.get("lang", "python"),
                q.get("created_at") or scheduler.iso(scheduler.utcnow()),
            ),
        )

    def get_question(self, qid: str) -> dict | None:
        row = self._one("SELECT * FROM questions WHERE id=?", (qid,))
        if not row:
            return None
        q = dict(row)
        q["tests"] = json.loads(q["tests"])
        q["hints"] = json.loads(q["hints"])
        return q

    def list_questions(self, concept_key: str | None = None) -> list[dict]:
        if concept_key:
            rows = self._q("SELECT id FROM questions WHERE concept_key=? ORDER BY id", (concept_key,))
        else:
            rows = self._q("SELECT id FROM questions ORDER BY id")
        return [self.get_question(r["id"]) for r in rows]

    def question_count(self, concept_key: str | None = None) -> int:
        if concept_key:
            row = self._one("SELECT COUNT(*) AS n FROM questions WHERE concept_key=?", (concept_key,))
        else:
            row = self._one("SELECT COUNT(*) AS n FROM questions")
        return int(row["n"]) if row else 0

    def public_question(self, q: dict) -> dict:
        """给前端的题目视图：隐藏用例只保留名字与条数，不暴露期望值。"""
        public_tests = []
        hidden_count = 0
        for t in q["tests"]:
            if t.get("hidden"):
                hidden_count += 1
                public_tests.append({"name": "隐藏用例", "call": None, "expect": None, "hidden": True})
            else:
                public_tests.append({"name": t["name"], "call": t["call"], "expect": t["expect"], "hidden": False})
        concept = self.get_concept(q["concept_key"]) or {}
        return {
            "id": q["id"],
            "concept_key": q["concept_key"],
            "concept_name": concept.get("name", q["concept_key"]),
            "kind": q["kind"],
            "title": q["title"],
            "prompt": q["prompt"],
            "starter_code": q["starter_code"],
            "lang": q.get("lang", "python"),
            "hints_count": len(q["hints"]),
            "answer_hint_level": len(q["hints"]) + 1,
            "tests": public_tests,
            "hidden_count": hidden_count,
            "source": q.get("source", "seed"),
        }

    # ---------- 尝试记录 ----------
    def recent_attempts(self, limit: int = 20) -> list[dict]:
        rows = self._q("SELECT * FROM attempts ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(r) for r in rows]

    def insert_attempt(
        self,
        *,
        question_id: str,
        concept_key: str,
        code: str,
        status: str,
        error_kind: str | None,
        message: str | None,
        hint_level: int,
        passed_cases: int,
        total_cases: int,
        duration_ms: int,
        created_at: str | None = None,
    ) -> None:
        self._x(
            "INSERT INTO attempts(question_id, concept_key, code, status, error_kind, message, hint_level, passed_cases, total_cases, duration_ms, created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                question_id,
                concept_key,
                code,
                status,
                error_kind,
                message,
                hint_level,
                passed_cases,
                total_cases,
                duration_ms,
                created_at or scheduler.iso(scheduler.utcnow()),
            ),
        )

    def passed_question_ids(self, concept_key: str) -> set[str]:
        rows = self._q(
            "SELECT DISTINCT question_id FROM attempts WHERE concept_key=? AND status='passed'",
            (concept_key,),
        )
        return {r["question_id"] for r in rows}

    # ---------- 卡点卡片 ----------
    def _card_row(self, concept_key: str, error_kind: str) -> dict | None:
        row = self._one("SELECT * FROM cards WHERE concept_key=? AND error_kind=?", (concept_key, error_kind))
        return dict(row) if row else None

    def note_failure(self, concept_key: str, error_kind: str, question_id: str, message: str, now: datetime | None = None) -> None:
        now = now or scheduler.utcnow()
        upd = scheduler.on_failure(now)
        existing = self._card_row(concept_key, error_kind)
        if existing:
            self._x(
                "UPDATE cards SET question_id=?, note=?, reps=reps+1, streak=0, interval_idx=0, resolved=0, last_failed_at=?, next_due_at=? WHERE id=?",
                (question_id, message or "", upd["last_failed_at"], upd["next_due_at"], existing["id"]),
            )
        else:
            self._x(
                "INSERT INTO cards(concept_key, error_kind, question_id, note, reps, streak, interval_idx, resolved, created_at, last_failed_at, next_due_at) "
                "VALUES (?,?,?,?,1,0,0,0,?,?,?)",
                (
                    concept_key,
                    error_kind,
                    question_id,
                    message or "",
                    scheduler.iso(now),
                    upd["last_failed_at"],
                    upd["next_due_at"],
                ),
            )

    def note_success(self, concept_key: str, now: datetime | None = None) -> list[dict]:
        """答对：该概念下所有未消除的卡点前进一步。返回更新后的卡片。"""
        now = now or scheduler.utcnow()
        cards = [dict(r) for r in self._q("SELECT * FROM cards WHERE concept_key=? AND resolved=0", (concept_key,))]
        for card in cards:
            upd = scheduler.on_success(card, now)
            self._x(
                "UPDATE cards SET streak=?, interval_idx=?, next_due_at=?, resolved=? WHERE id=?",
                (upd["streak"], upd["interval_idx"], upd["next_due_at"], upd["resolved"], card["id"]),
            )
        return cards

    def list_cards(self) -> list[dict]:
        rows = self._q("SELECT * FROM cards ORDER BY resolved, next_due_at, id")
        return [dict(r) for r in rows]

    def due_cards(self, now: datetime | None = None) -> list[dict]:
        now = now or scheduler.utcnow()
        rows = self._q(
            "SELECT * FROM cards WHERE resolved=0 AND next_due_at IS NOT NULL AND next_due_at <= ? ORDER BY next_due_at",
            (scheduler.iso(now),),
        )
        return [dict(r) for r in rows]

    # ---------- 设置 ----------
    def get_setting(self, key: str, default: str | None = None) -> str | None:
        row = self._one("SELECT value FROM settings WHERE key=?", (key,))
        return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        self._x(
            "INSERT INTO settings(key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )

    def get_settings(self) -> dict[str, str]:
        return {r["key"]: r["value"] for r in self._q("SELECT key, value FROM settings")}

    # ---------- 汇总 ----------
    def concept_stats(self, concept_key: str, now: datetime | None = None) -> dict:
        now = now or scheduler.utcnow()
        passed_q = self.passed_question_ids(concept_key)
        total_q = self.question_count(concept_key)
        cards = [dict(r) for r in self._q("SELECT * FROM cards WHERE concept_key=?", (concept_key,))]
        open_cards = [c for c in cards if not c["resolved"]]
        due = [c for c in open_cards if c["next_due_at"] and c["next_due_at"] <= scheduler.iso(now)]
        mastered = len(passed_q) >= MASTERY_PASSED_QUESTIONS and len(open_cards) == 0
        return {
            "passed_questions": len(passed_q),
            "total_questions": total_q,
            "open_cards": len(open_cards),
            "due_cards": len(due),
            "mastered": mastered,
        }

    def overview(self, now: datetime | None = None) -> dict:
        now = now or scheduler.utcnow()
        concepts = []
        for c in self.list_concepts():
            st = self.concept_stats(c["key"], now)
            concepts.append({**c, **st})
        due = self.due_cards(now)
        total_attempts = self._one("SELECT COUNT(*) AS n FROM attempts")
        passed_attempts = self._one("SELECT COUNT(*) AS n FROM attempts WHERE status='passed'")
        return {
            "concepts": concepts,
            "due_count": len(due),
            "due": due,
            "mastered_count": sum(1 for c in concepts if c["mastered"]),
            "concept_count": len(concepts),
            "attempts": int(total_attempts["n"]) if total_attempts else 0,
            "passed_attempts": int(passed_attempts["n"]) if passed_attempts else 0,
            "question_count": self.question_count(),
        }

    def next_question(self, now: datetime | None = None, concept_key: str | None = None) -> dict:
        """选题：先清到期复习 → 再推未掌握概念的新题 → 最后刷已掌握概念的题。

        指定 concept_key 时只从该概念/项目里挑题（优先没做过的）。
        """
        now = now or scheduler.utcnow()
        if concept_key:
            if not self.get_concept(concept_key):
                raise LookupError(f"概念不存在：{concept_key}")
            qs = self.list_questions(concept_key)
            if not qs:
                raise LookupError(f"「{concept_key}」下还没有题目")
            passed = self.passed_question_ids(concept_key)
            fresh = [q for q in qs if q["id"] not in passed]
            if fresh:
                return {"question": self.public_question(fresh[0]), "reason": "new", "card": None}
            rows = self._q(
                "SELECT q.id AS id, MAX(a.created_at) AS last_at FROM questions q "
                "LEFT JOIN attempts a ON a.question_id = q.id WHERE q.concept_key = ? GROUP BY q.id "
                "ORDER BY (last_at IS NULL) DESC, last_at ASC",
                (concept_key,),
            )
            q = self.get_question(rows[0]["id"]) if rows else qs[0]
            return {"question": self.public_question(q), "reason": "practice", "card": None}
        due = self.due_cards(now)
        if due:
            card = due[0]
            key = card["concept_key"]
            qs = self.list_questions(key)
            passed = self.passed_question_ids(key)
            fresh = [q for q in qs if q["id"] not in passed]
            if fresh:
                return {"question": self.public_question(fresh[0]), "reason": "review", "card": card}
            alt = [q for q in qs if q["id"] != card.get("question_id")] or qs
            return {"question": self.public_question(alt[0]), "reason": "review", "card": card}

        for c in self.list_concepts():
            st = self.concept_stats(c["key"], now)
            if st["mastered"]:
                continue
            passed = self.passed_question_ids(c["key"])
            fresh = [q for q in self.list_questions(c["key"]) if q["id"] not in passed]
            if fresh:
                return {"question": self.public_question(fresh[0]), "reason": "new", "card": None}

        # 全部掌握或已无新题：挑最久没做的那道复习
        rows = self._q(
            "SELECT q.id AS id, MAX(a.created_at) AS last_at FROM questions q "
            "LEFT JOIN attempts a ON a.question_id = q.id GROUP BY q.id "
            "ORDER BY (last_at IS NULL) DESC, last_at ASC"
        )
        if not rows:
            raise LookupError("题库为空")
        q = self.get_question(rows[0]["id"])
        return {"question": self.public_question(q), "reason": "practice", "card": None}

    def heatmap(self) -> dict:
        """概念 × 错误类型 的卡点数与当前状态，供档案页展示。"""
        concepts = [c["key"] for c in self.list_concepts()]
        cells: dict[str, dict[str, dict]] = {k: {} for k in concepts}
        for card in self.list_cards():
            if card["concept_key"] not in cells:
                continue
            cells[card["concept_key"]][card["error_kind"]] = {
                "reps": card["reps"],
                "streak": card["streak"],
                "resolved": bool(card["resolved"]),
                "interval_idx": card["interval_idx"],
                "next_due_at": card["next_due_at"],
                "last_failed_at": card["last_failed_at"],
                "note": card["note"],
            }
        return {"concepts": concepts, "error_kinds": list(ERROR_KINDS), "cells": cells}
