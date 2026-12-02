"""Blueprint Repair Studio — Flask web application."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

from flask import Flask, flash, g, redirect, render_template, request, url_for

from blueprint_engine import (
    DIFFICULTIES,
    BlueprintSpec,
    QuestionItem,
    evaluate_paper,
    rank_what_if_swaps,
)
from db import get_connection, init_db


def create_app(db_path: Path | str | None = None) -> Flask:
    app = Flask(__name__)
    app.secret_key = os.environ.get("FLASK_SECRET_KEY", "blueprint-repair-studio-dev-key")
    if db_path is not None:
        app.config["DB_PATH"] = str(db_path)

    init_db(app.config.get("DB_PATH"))

    def get_db() -> sqlite3.Connection:
        if "db" not in g:
            g.db = get_connection(app.config.get("DB_PATH"))
        return g.db

    @app.teardown_appcontext
    def close_db(_exc: BaseException | None) -> None:
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def _load_all_questions(db: sqlite3.Connection) -> list[QuestionItem]:
        rows = db.execute(
            "SELECT id, text, topic, difficulty, marks FROM questions ORDER BY topic, difficulty, marks, id"
        ).fetchall()
        return [
            QuestionItem(
                id=r["id"],
                text=r["text"],
                topic=r["topic"],
                difficulty=r["difficulty"],
                marks=r["marks"],
            )
            for r in rows
        ]

    def _load_blueprint_spec(db: sqlite3.Connection, blueprint_id: int) -> BlueprintSpec | None:
        bp = db.execute(
            "SELECT id, name, total_marks FROM blueprints WHERE id = ?",
            (blueprint_id,),
        ).fetchone()
        if bp is None:
            return None

        t_rows = db.execute(
            "SELECT topic, target_marks FROM blueprint_topic_targets WHERE blueprint_id = ? ORDER BY topic",
            (blueprint_id,),
        ).fetchall()
        d_rows = db.execute(
            "SELECT difficulty, target_marks FROM blueprint_difficulty_targets WHERE blueprint_id = ?",
            (blueprint_id,),
        ).fetchall()

        return BlueprintSpec(
            id=bp["id"],
            name=bp["name"],
            total_marks=bp["total_marks"],
            topic_targets={r["topic"]: r["target_marks"] for r in t_rows},
            difficulty_targets={r["difficulty"]: r["target_marks"] for r in d_rows},
        )

    def _load_paper_questions(db: sqlite3.Connection, paper_id: int) -> list[QuestionItem]:
        rows = db.execute(
            """
            SELECT q.id, q.text, q.topic, q.difficulty, q.marks
            FROM paper_questions pq
            JOIN questions q ON q.id = pq.question_id
            WHERE pq.paper_id = ?
            ORDER BY pq.position, q.id
            """,
            (paper_id,),
        ).fetchall()
        return [
            QuestionItem(
                id=r["id"],
                text=r["text"],
                topic=r["topic"],
                difficulty=r["difficulty"],
                marks=r["marks"],
            )
            for r in rows
        ]

    @app.context_processor
    def inject_nav_context() -> dict[str, Any]:
        db = get_db()
        first_paper = db.execute("SELECT id FROM papers ORDER BY id LIMIT 1").fetchone()
        return {
            "default_paper_id": first_paper["id"] if first_paper else None,
            "difficulties": DIFFICULTIES,
        }

    @app.route("/")
    def index():
        db = get_db()
        first_paper = db.execute("SELECT id FROM papers ORDER BY id LIMIT 1").fetchone()
        if first_paper:
            return redirect(url_for("paper_builder", paper_id=first_paper["id"]))
        return redirect(url_for("questions_page"))

    # ------------------------------------------------------------------
    # Screen 1: Question Bank
    # ------------------------------------------------------------------
    @app.route("/questions", methods=["GET"])
    def questions_page():
        db = get_db()
        topic_filter = request.args.get("topic", "").strip()
        diff_filter = request.args.get("difficulty", "").strip()
        edit_id_raw = request.args.get("edit", "").strip()

        topics = [
            r["topic"]
            for r in db.execute("SELECT DISTINCT topic FROM questions ORDER BY topic").fetchall()
        ]

        query = "SELECT id, text, topic, difficulty, marks FROM questions WHERE 1=1"
        params: list[Any] = []
        if topic_filter:
            query += " AND topic = ?"
            params.append(topic_filter)
        if diff_filter in DIFFICULTIES:
            query += " AND difficulty = ?"
            params.append(diff_filter)
        query += " ORDER BY id DESC"
        questions = db.execute(query, params).fetchall()

        edit_question = None
        if edit_id_raw.isdigit():
            edit_question = db.execute(
                "SELECT id, text, topic, difficulty, marks FROM questions WHERE id = ?",
                (int(edit_id_raw),),
            ).fetchone()

        return render_template(
            "questions.html",
            active_page="questions",
            questions=questions,
            topics=topics,
            topic_filter=topic_filter,
            diff_filter=diff_filter,
            edit_question=edit_question,
        )

    @app.route("/questions/save", methods=["POST"])
    def save_question():
        db = get_db()
        qid_raw = request.form.get("question_id", "").strip()
        text = request.form.get("text", "").strip()
        topic = request.form.get("topic", "").strip()
        difficulty = request.form.get("difficulty", "").strip()
        marks_raw = request.form.get("marks", "").strip()

        errors: list[str] = []
        if not text:
            errors.append("Question text is required.")
        if not topic:
            errors.append("Topic is required.")
        if difficulty not in DIFFICULTIES:
            errors.append("Difficulty must be Easy, Medium, or Hard.")

        marks = 0
        try:
            marks = int(marks_raw)
            if marks <= 0:
                errors.append("Marks must be a positive whole number.")
        except ValueError:
            errors.append("Marks must be a positive whole number.")

        if errors:
            for err in errors:
                flash(err, "error")
            if qid_raw.isdigit():
                return redirect(url_for("questions_page", edit=qid_raw))
            return redirect(url_for("questions_page"))

        if qid_raw:
            if not qid_raw.isdigit():
                flash("Invalid question ID.", "error")
                return redirect(url_for("questions_page"))
            qid = int(qid_raw)
            with db:
                cur = db.execute(
                    "UPDATE questions SET text = ?, topic = ?, difficulty = ?, marks = ? WHERE id = ?",
                    (text, topic, difficulty, marks, qid),
                )
            if cur.rowcount == 0:
                flash("Question not found.", "error")
            else:
                flash("Question updated.", "success")
        else:
            with db:
                db.execute(
                    "INSERT INTO questions (text, topic, difficulty, marks) VALUES (?, ?, ?, ?)",
                    (text, topic, difficulty, marks),
                )
            flash("Question added to bank.", "success")

        return redirect(url_for("questions_page"))

    # ------------------------------------------------------------------
    # Screen 2: Blueprint Editor
    # ------------------------------------------------------------------
    @app.route("/blueprints", methods=["GET"])
    def blueprints_page():
        db = get_db()
        blueprints = db.execute(
            "SELECT id, name, total_marks FROM blueprints ORDER BY id"
        ).fetchall()

        is_new = request.args.get("new") == "1"
        bp_id_raw = request.args.get("blueprint_id", "").strip()

        selected_bp: BlueprintSpec | None = None
        if not is_new:
            if bp_id_raw.isdigit():
                selected_bp = _load_blueprint_spec(db, int(bp_id_raw))
            elif blueprints:
                selected_bp = _load_blueprint_spec(db, blueprints[0]["id"])

        known_topics = {
            r["topic"]
            for r in db.execute("SELECT DISTINCT topic FROM questions").fetchall()
        }
        if selected_bp:
            known_topics.update(selected_bp.topic_targets.keys())

        topic_rows = []
        for topic in sorted(known_topics):
            topic_rows.append(
                {
                    "topic": topic,
                    "target": selected_bp.topic_targets.get(topic, 0) if selected_bp else 0,
                }
            )
        if not topic_rows:
            topic_rows = [{"topic": "Databases", "target": 0}, {"topic": "Networking", "target": 0}]

        return render_template(
            "blueprints.html",
            active_page="blueprints",
            blueprints=blueprints,
            selected_bp=selected_bp,
            is_new=is_new,
            topic_rows=topic_rows,
        )

    @app.route("/blueprints/save", methods=["POST"])
    def save_blueprint():
        db = get_db()
        bp_id_raw = request.form.get("blueprint_id", "").strip()
        name = request.form.get("name", "").strip()
        total_raw = request.form.get("total_marks", "").strip()

        topic_names = request.form.getlist("topic_name")
        topic_marks_list = request.form.getlist("topic_marks")

        errors: list[str] = []
        if not name:
            errors.append("Blueprint name is required.")

        total_marks = 0
        try:
            total_marks = int(total_raw)
            if total_marks <= 0:
                errors.append("Total marks must be a positive whole number.")
        except ValueError:
            errors.append("Total marks must be a positive whole number.")

        topic_targets: dict[str, int] = {}
        for t_name_raw, t_marks_raw in zip(topic_names, topic_marks_list):
            t_name = t_name_raw.strip()
            t_val_str = t_marks_raw.strip()
            if not t_name and not t_val_str:
                continue
            if not t_name:
                errors.append("Every topic target row with marks must have a topic name.")
                continue
            if t_name in topic_targets:
                errors.append(f"Duplicate topic '{t_name}' in blueprint targets.")
                continue
            try:
                t_val = int(t_val_str or "0")
                if t_val < 0:
                    errors.append(f"Marks for topic '{t_name}' cannot be negative.")
                    continue
                topic_targets[t_name] = t_val
            except ValueError:
                errors.append(f"Marks for topic '{t_name}' must be a whole number.")

        if not topic_targets:
            errors.append("Add at least one topic target.")

        difficulty_targets: dict[str, int] = {}
        for diff in DIFFICULTIES:
            d_raw = request.form.get(f"diff_{diff}", "0").strip()
            try:
                d_val = int(d_raw or "0")
                if d_val < 0:
                    errors.append(f"Marks for {diff} cannot be negative.")
                else:
                    difficulty_targets[diff] = d_val
            except ValueError:
                errors.append(f"Marks for {diff} must be a whole number.")

        if not errors:
            topic_sum = sum(topic_targets.values())
            diff_sum = sum(difficulty_targets.values())
            if topic_sum != total_marks:
                errors.append(
                    f"Topic targets sum to {topic_sum}, which must equal Total Marks ({total_marks})."
                )
            if diff_sum != total_marks:
                errors.append(
                    f"Difficulty targets sum to {diff_sum}, which must equal Total Marks ({total_marks})."
                )

        if errors:
            for err in errors:
                flash(err, "error")
            if bp_id_raw.isdigit():
                return redirect(url_for("blueprints_page", blueprint_id=bp_id_raw))
            return redirect(url_for("blueprints_page", new="1"))

        try:
            with db:
                if bp_id_raw:
                    if not bp_id_raw.isdigit():
                        flash("Invalid blueprint ID.", "error")
                        return redirect(url_for("blueprints_page"))
                    bp_id = int(bp_id_raw)
                    cur = db.execute(
                        "UPDATE blueprints SET name = ?, total_marks = ? WHERE id = ?",
                        (name, total_marks, bp_id),
                    )
                    if cur.rowcount == 0:
                        flash("Blueprint not found.", "error")
                        return redirect(url_for("blueprints_page"))
                    db.execute(
                        "DELETE FROM blueprint_topic_targets WHERE blueprint_id = ?",
                        (bp_id,),
                    )
                    db.execute(
                        "DELETE FROM blueprint_difficulty_targets WHERE blueprint_id = ?",
                        (bp_id,),
                    )
                else:
                    cur = db.execute(
                        "INSERT INTO blueprints (name, total_marks) VALUES (?, ?)",
                        (name, total_marks),
                    )
                    bp_id = cur.lastrowid

                for topic, target in topic_targets.items():
                    db.execute(
                        "INSERT INTO blueprint_topic_targets (blueprint_id, topic, target_marks) VALUES (?, ?, ?)",
                        (bp_id, topic, target),
                    )
                for diff, target in difficulty_targets.items():
                    db.execute(
                        "INSERT INTO blueprint_difficulty_targets (blueprint_id, difficulty, target_marks) VALUES (?, ?, ?)",
                        (bp_id, diff, target),
                    )
        except sqlite3.IntegrityError:
            flash(f"A blueprint named '{name}' already exists.", "error")
            if bp_id_raw.isdigit():
                return redirect(url_for("blueprints_page", blueprint_id=bp_id_raw))
            return redirect(url_for("blueprints_page", new="1"))

        flash(f"Blueprint '{name}' saved.", "success")
        return redirect(url_for("blueprints_page", blueprint_id=bp_id))

    # ------------------------------------------------------------------
    # Screen 3: Paper Builder
    # ------------------------------------------------------------------
    @app.route("/papers", methods=["GET"])
    @app.route("/papers/<int:paper_id>", methods=["GET"])
    def paper_builder(paper_id: int | None = None):
        db = get_db()
        papers = db.execute(
            """
            SELECT p.id, p.name, p.blueprint_id, b.name AS blueprint_name, b.total_marks
            FROM papers p
            JOIN blueprints b ON b.id = p.blueprint_id
            ORDER BY p.id
            """
        ).fetchall()
        blueprints = db.execute(
            "SELECT id, name, total_marks FROM blueprints ORDER BY id"
        ).fetchall()
        all_questions = _load_all_questions(db)

        if paper_id is None and papers:
            paper_id = papers[0]["id"]

        current_paper = None
        selected_ids: set[int] = set()
        selected_blueprint: BlueprintSpec | None = None
        if paper_id is not None:
            current_paper = db.execute(
                "SELECT id, name, blueprint_id, updated_at FROM papers WHERE id = ?",
                (paper_id,),
            ).fetchone()
            if current_paper is None:
                flash("Paper not found.", "error")
                return redirect(url_for("paper_builder"))
            selected_blueprint = _load_blueprint_spec(db, current_paper["blueprint_id"])
            paper_qs = _load_paper_questions(db, paper_id)
            selected_ids = {q.id for q in paper_qs}

        running_total = sum(q.marks for q in all_questions if q.id in selected_ids)

        return render_template(
            "paper_builder.html",
            active_page="papers",
            papers=papers,
            blueprints=blueprints,
            current_paper=current_paper,
            selected_blueprint=selected_blueprint,
            all_questions=all_questions,
            selected_ids=selected_ids,
            running_total=running_total,
        )

    @app.route("/papers/create", methods=["POST"])
    def create_paper():
        db = get_db()
        name = request.form.get("name", "").strip()
        bp_id_raw = request.form.get("blueprint_id", "").strip()

        if not name:
            flash("Paper name is required.", "error")
            return redirect(url_for("paper_builder"))
        if not bp_id_raw.isdigit():
            flash("Select a valid blueprint.", "error")
            return redirect(url_for("paper_builder"))

        bp_id = int(bp_id_raw)
        bp = db.execute("SELECT id FROM blueprints WHERE id = ?", (bp_id,)).fetchone()
        if bp is None:
            flash("Selected blueprint does not exist.", "error")
            return redirect(url_for("paper_builder"))

        try:
            with db:
                cur = db.execute(
                    "INSERT INTO papers (name, blueprint_id) VALUES (?, ?)",
                    (name, bp_id),
                )
                new_id = cur.lastrowid
        except sqlite3.IntegrityError:
            flash(f"A paper named '{name}' already exists.", "error")
            return redirect(url_for("paper_builder"))

        flash(f"Created paper '{name}'. Select questions and save your draft.", "success")
        return redirect(url_for("paper_builder", paper_id=new_id))

    @app.route("/papers/<int:paper_id>/save", methods=["POST"])
    def save_paper(paper_id: int):
        db = get_db()
        paper = db.execute("SELECT id FROM papers WHERE id = ?", (paper_id,)).fetchone()
        if paper is None:
            flash("Paper not found.", "error")
            return redirect(url_for("paper_builder"))

        name = request.form.get("name", "").strip()
        bp_id_raw = request.form.get("blueprint_id", "").strip()
        raw_q_ids = request.form.getlist("question_ids")

        if not name:
            flash("Paper name cannot be empty.", "error")
            return redirect(url_for("paper_builder", paper_id=paper_id))
        if not bp_id_raw.isdigit():
            flash("Select a valid blueprint.", "error")
            return redirect(url_for("paper_builder", paper_id=paper_id))

        bp_id = int(bp_id_raw)
        if db.execute("SELECT 1 FROM blueprints WHERE id = ?", (bp_id,)).fetchone() is None:
            flash("Selected blueprint does not exist.", "error")
            return redirect(url_for("paper_builder", paper_id=paper_id))

        # Deduplicate while preserving order
        deduped_q_ids: list[int] = []
        seen: set[int] = set()
        for raw_qid in raw_q_ids:
            if not raw_qid.isdigit():
                flash("Invalid question selection.", "error")
                return redirect(url_for("paper_builder", paper_id=paper_id))
            qid = int(raw_qid)
            if qid not in seen:
                seen.add(qid)
                deduped_q_ids.append(qid)

        if deduped_q_ids:
            placeholders = ",".join("?" for _ in deduped_q_ids)
            found_rows = db.execute(
                f"SELECT id FROM questions WHERE id IN ({placeholders})",
                deduped_q_ids,
            ).fetchall()
            if len(found_rows) != len(deduped_q_ids):
                flash("One or more selected questions do not exist.", "error")
                return redirect(url_for("paper_builder", paper_id=paper_id))

        try:
            with db:
                db.execute(
                    "UPDATE papers SET name = ?, blueprint_id = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (name, bp_id, paper_id),
                )
                db.execute("DELETE FROM paper_questions WHERE paper_id = ?", (paper_id,))
                for pos, qid in enumerate(deduped_q_ids):
                    db.execute(
                        "INSERT INTO paper_questions (paper_id, question_id, position) VALUES (?, ?, ?)",
                        (paper_id, qid, pos),
                    )
        except sqlite3.IntegrityError:
            flash(f"A paper named '{name}' already exists.", "error")
            return redirect(url_for("paper_builder", paper_id=paper_id))

        flash("Draft saved.", "success")
        if request.form.get("action") == "save_and_check":
            return redirect(url_for("paper_results", paper_id=paper_id))
        return redirect(url_for("paper_builder", paper_id=paper_id))

    # ------------------------------------------------------------------
    # Screen 4: Results and What-If Swaps
    # ------------------------------------------------------------------
    @app.route("/results", methods=["GET"])
    def results_shortcut():
        db = get_db()
        first_paper = db.execute("SELECT id FROM papers ORDER BY id LIMIT 1").fetchone()
        if first_paper:
            return redirect(url_for("paper_results", paper_id=first_paper["id"]))
        flash("Create and save a paper first to run a blueprint check.", "info")
        return redirect(url_for("paper_builder"))

    @app.route("/papers/<int:paper_id>/results", methods=["GET"])
    def paper_results(paper_id: int):
        db = get_db()
        paper = db.execute(
            "SELECT id, name, blueprint_id, updated_at FROM papers WHERE id = ?",
            (paper_id,),
        ).fetchone()
        if paper is None:
            flash("Paper not found.", "error")
            return redirect(url_for("paper_builder"))

        blueprint = _load_blueprint_spec(db, paper["blueprint_id"])
        if blueprint is None:
            flash("Linked blueprint not found.", "error")
            return redirect(url_for("paper_builder", paper_id=paper_id))

        paper_questions = _load_paper_questions(db, paper_id)
        bank_questions = _load_all_questions(db)

        evaluation = evaluate_paper(paper_questions, blueprint)
        swaps = rank_what_if_swaps(paper_questions, bank_questions, blueprint, max_suggestions=3)

        # Build JSON-safe preview payloads for client-side What-If preview
        swap_previews: list[dict[str, Any]] = []
        for idx, swap in enumerate(swaps):
            after_map = {}
            for key, row in swap["after_rows"].items():
                after_map[key] = {
                    "actual": row["actual"],
                    "status": row["status"],
                    "is_match": row["is_match"],
                }
            worsened_keys = [r["key"] for r in swap["affected_rows"] if r["worsened"]]
            swap_previews.append(
                {
                    "index": idx,
                    "label": swap["label"],
                    "fixes_all": swap["fixes_all"],
                    "outgoing_id": swap["outgoing"].id,
                    "replacement_id": swap["replacement"].id,
                    "after_rows": after_map,
                    "worsened_keys": worsened_keys,
                }
            )

        return render_template(
            "results.html",
            active_page="results",
            paper=paper,
            blueprint=blueprint,
            paper_questions=paper_questions,
            evaluation=evaluation,
            swaps=swaps,
            swap_previews=swap_previews,
        )

    @app.route("/papers/<int:paper_id>/apply-swap", methods=["POST"])
    def apply_swap(paper_id: int):
        db = get_db()
        paper = db.execute("SELECT id FROM papers WHERE id = ?", (paper_id,)).fetchone()
        if paper is None:
            flash("Paper not found.", "error")
            return redirect(url_for("paper_builder"))

        outgoing_raw = request.form.get("outgoing_id", "").strip()
        replacement_raw = request.form.get("replacement_id", "").strip()
        if not outgoing_raw.isdigit() or not replacement_raw.isdigit():
            flash("Invalid swap parameters.", "error")
            return redirect(url_for("paper_results", paper_id=paper_id))

        outgoing_id = int(outgoing_raw)
        replacement_id = int(replacement_raw)

        in_paper = db.execute(
            "SELECT position FROM paper_questions WHERE paper_id = ? AND question_id = ?",
            (paper_id, outgoing_id),
        ).fetchone()
        if in_paper is None:
            flash("The outgoing question is no longer in this paper.", "error")
            return redirect(url_for("paper_results", paper_id=paper_id))

        already_in_paper = db.execute(
            "SELECT 1 FROM paper_questions WHERE paper_id = ? AND question_id = ?",
            (paper_id, replacement_id),
        ).fetchone()
        if already_in_paper is not None:
            flash("The replacement question is already in this paper.", "error")
            return redirect(url_for("paper_results", paper_id=paper_id))

        outgoing_q = db.execute(
            "SELECT id, marks FROM questions WHERE id = ?",
            (outgoing_id,),
        ).fetchone()
        replacement_q = db.execute(
            "SELECT id, marks FROM questions WHERE id = ?",
            (replacement_id,),
        ).fetchone()
        if outgoing_q is None or replacement_q is None:
            flash("Question not found.", "error")
            return redirect(url_for("paper_results", paper_id=paper_id))

        if outgoing_q["marks"] != replacement_q["marks"]:
            flash("Replacement question must have the same marks as the outgoing question.", "error")
            return redirect(url_for("paper_results", paper_id=paper_id))

        with db:
            db.execute(
                "DELETE FROM paper_questions WHERE paper_id = ? AND question_id = ?",
                (paper_id, outgoing_id),
            )
            db.execute(
                "INSERT INTO paper_questions (paper_id, question_id, position) VALUES (?, ?, ?)",
                (paper_id, replacement_id, in_paper["position"]),
            )
            db.execute(
                "UPDATE papers SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (paper_id,),
            )

        flash("Swap applied and blueprint results recalculated.", "success")
        return redirect(url_for("paper_results", paper_id=paper_id))

    return app


app = create_app()

if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "5050"))
    app.run(host=host, port=port, debug=False)
