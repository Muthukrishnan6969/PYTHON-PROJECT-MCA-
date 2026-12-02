"""SQLite persistence and demo seeding for Blueprint Repair Studio."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "blueprint_studio.db"


def get_db_path() -> Path:
    env_path = os.environ.get("BLUEPRINT_DB_PATH")
    if env_path:
        return Path(env_path)
    return DEFAULT_DB_PATH


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    target = Path(db_path) if db_path is not None else get_db_path()
    conn = sqlite3.connect(target)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    topic TEXT NOT NULL,
    difficulty TEXT NOT NULL CHECK (difficulty IN ('Easy', 'Medium', 'Hard')),
    marks INTEGER NOT NULL CHECK (marks > 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS blueprints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    total_marks INTEGER NOT NULL CHECK (total_marks > 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS blueprint_topic_targets (
    blueprint_id INTEGER NOT NULL,
    topic TEXT NOT NULL,
    target_marks INTEGER NOT NULL CHECK (target_marks >= 0),
    PRIMARY KEY (blueprint_id, topic),
    FOREIGN KEY (blueprint_id) REFERENCES blueprints (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS blueprint_difficulty_targets (
    blueprint_id INTEGER NOT NULL,
    difficulty TEXT NOT NULL CHECK (difficulty IN ('Easy', 'Medium', 'Hard')),
    target_marks INTEGER NOT NULL CHECK (target_marks >= 0),
    PRIMARY KEY (blueprint_id, difficulty),
    FOREIGN KEY (blueprint_id) REFERENCES blueprints (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS papers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    blueprint_id INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (blueprint_id) REFERENCES blueprints (id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS paper_questions (
    paper_id INTEGER NOT NULL,
    question_id INTEGER NOT NULL,
    position INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (paper_id, question_id),
    FOREIGN KEY (paper_id) REFERENCES papers (id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES questions (id) ON DELETE RESTRICT
);
"""


def init_db(db_path: Path | str | None = None) -> None:
    """Create schema tables if missing and seed demo data when the database is empty."""
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
        seed_demo_if_empty(conn)
    finally:
        conn.close()


def seed_demo_if_empty(conn: sqlite3.Connection) -> None:
    """Seed the CS301 Midterm demo only if no blueprints or questions exist."""
    existing = conn.execute("SELECT COUNT(*) AS cnt FROM blueprints").fetchone()["cnt"]
    existing_q = conn.execute("SELECT COUNT(*) AS cnt FROM questions").fetchone()["cnt"]
    if existing > 0 or existing_q > 0:
        return

    with conn:
        # 1. Blueprint: 50 marks (Databases 20, Networking 30; Easy 15, Medium 25, Hard 10)
        cur = conn.execute(
            "INSERT INTO blueprints (name, total_marks) VALUES (?, ?)",
            ("CS301 Midterm Blueprint", 50),
        )
        blueprint_id = cur.lastrowid

        for topic, target in (("Databases", 20), ("Networking", 30)):
            conn.execute(
                "INSERT INTO blueprint_topic_targets (blueprint_id, topic, target_marks) VALUES (?, ?, ?)",
                (blueprint_id, topic, target),
            )

        for diff, target in (("Easy", 15), ("Medium", 25), ("Hard", 10)):
            conn.execute(
                "INSERT INTO blueprint_difficulty_targets (blueprint_id, difficulty, target_marks) VALUES (?, ?, ?)",
                (blueprint_id, diff, target),
            )

        # 2. Questions:
        # Selected in draft (Total 50, Databases 15, Networking 35; Easy 15, Medium 25, Hard 10)
        selected_questions = [
            (
                "Define first, second, and third normal forms with a brief example.",
                "Databases",
                "Easy",
                5,
            ),
            (
                "Design a B+ tree index insertion trace and analyze page split costs under concurrent transactions.",
                "Databases",
                "Hard",
                10,
            ),
            (
                "Compare TCP and UDP header structures and list two use cases for each protocol.",
                "Networking",
                "Easy",
                10,
            ),
            (
                "Calculate subnet masks and host ranges for a /26 CIDR block split across three departments.",
                "Networking",
                "Medium",
                10,
            ),
            (
                "Explain how ARP resolution and MAC learning operate across an Ethernet switch.",
                "Networking",
                "Medium",
                10,
            ),
            (
                "Trace TCP congestion window changes during slow start and fast recovery after a triple duplicate ACK.",
                "Networking",
                "Medium",
                5,
            ),
        ]

        selected_ids: list[int] = []
        for text, topic, difficulty, marks in selected_questions:
            q_cur = conn.execute(
                "INSERT INTO questions (text, topic, difficulty, marks) VALUES (?, ?, ?, ?)",
                (text, topic, difficulty, marks),
            )
            selected_ids.append(q_cur.lastrowid)

        # Unused questions in bank (including the 5-mark Medium Databases swap target)
        unused_questions = [
            (
                "Write an SQL query using window functions to rank students by GPA within each department.",
                "Databases",
                "Medium",
                5,
            ),
            (
                "Explain the difference between a primary key and a foreign key in relational schemas.",
                "Databases",
                "Easy",
                5,
            ),
            (
                "Describe how DNS recursive and iterative queries resolve a domain name.",
                "Networking",
                "Easy",
                5,
            ),
            (
                "Evaluate two-phase locking vs. MVCC for preventing phantom reads in OLTP workloads.",
                "Databases",
                "Hard",
                10,
            ),
        ]
        for text, topic, difficulty, marks in unused_questions:
            conn.execute(
                "INSERT INTO questions (text, topic, difficulty, marks) VALUES (?, ?, ?, ?)",
                (text, topic, difficulty, marks),
            )

        # 3. Draft Paper linked to the blueprint
        paper_cur = conn.execute(
            "INSERT INTO papers (name, blueprint_id) VALUES (?, ?)",
            ("CS301 Midterm Draft A", blueprint_id),
        )
        paper_id = paper_cur.lastrowid

        for pos, qid in enumerate(selected_ids):
            conn.execute(
                "INSERT INTO paper_questions (paper_id, question_id, position) VALUES (?, ?, ?)",
                (paper_id, qid, pos),
            )
