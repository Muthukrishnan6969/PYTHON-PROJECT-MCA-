"""Phase 4: Flask Web App reusing Phase 3 classes (exceptions, models, checker)."""

import os
import sys
from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, url_for

# Ensure sibling modules resolve when run from project root or phase4_flask/
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checker import Checker
from exceptions import BlueprintCheckerError
from models import Blueprint, Paper, Question, QuestionBank, VALID_DIFFICULTIES


def build_sample_state():
    """Create initial fictional Python & SQL sample data."""
    bank = QuestionBank()
    for q in [
        Question("Q1", "Explain Python list vs tuple with examples.", 10, "Python", "Easy"),
        Question("Q2", "Write a Python function using recursion to compute factorial.", 10, "Python", "Medium"),
        Question("Q3", "Implement a Python decorator to time function execution.", 10, "Python", "Hard"),
        Question("Q4", "List four SQL aggregate functions with syntax.", 10, "SQL", "Easy"),
        Question("Q5", "Write an SQL JOIN query across Students and Enrollments.", 10, "SQL", "Medium"),
        Question("Q6", "Write a Python script to read and count words in a CSV file.", 10, "Python", "Medium"),
        Question("Q7", "Compare PRIMARY KEY and UNIQUE constraints in SQL.", 5, "SQL", "Easy"),
        Question("Q8", "Optimize a slow SQL subquery using indexing and CTEs.", 5, "SQL", "Hard"),
    ]:
        bank.add_question(q)

    blueprint = Blueprint(
        total=50,
        topics={"Python": 30, "SQL": 20},
        difficulties={"Easy": 20, "Medium": 20, "Hard": 10},
    )

    paper = Paper()
    for qid in ("Q1", "Q2", "Q3", "Q4", "Q5"):
        paper.add_question(bank.get_question(qid))

    return bank, blueprint, paper


def create_app():
    app = Flask(__name__)
    app.secret_key = os.environ.get("FLASK_SECRET_KEY", "question-paper-checker-secret")

    state = {}
    state["bank"], state["blueprint"], state["paper"] = build_sample_state()
    checker = Checker()

    @app.route("/")
    def index():
        return render_template(
            "index.html",
            active_page="home",
            question_count=len(state["bank"].list_questions()),
            paper_count=len(state["paper"].questions),
            paper_marks=state["paper"].total_marks(),
            blueprint=state["blueprint"],
        )

    @app.route("/questions", methods=["GET", "POST"])
    def questions():
        if request.method == "POST":
            qid = request.form.get("qid", "")
            text = request.form.get("text", "")
            topic = request.form.get("topic", "")
            difficulty = request.form.get("difficulty", "")
            marks = request.form.get("marks", "")
            try:
                q = Question(qid, text, marks, topic, difficulty)
                state["bank"].add_question(q)
                flash(f"Registered question {q.id} ({q.marks} marks, {q.topic}, {q.difficulty}).", "success")
                return redirect(url_for("questions"))
            except (BlueprintCheckerError, ValueError) as exc:
                flash(str(exc), "error")

        return render_template(
            "questions.html",
            active_page="questions",
            questions=state["bank"].list_questions(),
            difficulties=VALID_DIFFICULTIES,
        )

    @app.route("/blueprint", methods=["GET", "POST"])
    def blueprint():
        if request.method == "POST":
            total = request.form.get("total", "")
            python_marks = request.form.get("topic_python", "0")
            sql_marks = request.form.get("topic_sql", "0")
            easy_marks = request.form.get("diff_easy", "0")
            medium_marks = request.form.get("diff_medium", "0")
            hard_marks = request.form.get("diff_hard", "0")
            try:
                state["blueprint"] = Blueprint(
                    total=total,
                    topics={"Python": python_marks, "SQL": sql_marks},
                    difficulties={"Easy": easy_marks, "Medium": medium_marks, "Hard": hard_marks},
                )
                flash("Blueprint updated successfully.", "success")
                return redirect(url_for("blueprint"))
            except (BlueprintCheckerError, ValueError) as exc:
                flash(str(exc), "error")

        return render_template(
            "blueprint.html",
            active_page="blueprint",
            blueprint=state["blueprint"],
        )

    @app.route("/paper", methods=["GET", "POST"])
    def paper():
        if request.method == "POST":
            action = request.form.get("action", "")
            qid = request.form.get("qid", "")
            try:
                if action == "add":
                    q = state["bank"].get_question(qid)
                    state["paper"].add_question(q)
                    flash(f"Added {q.id} to paper.", "success")
                elif action == "remove":
                    state["paper"].remove_question(qid)
                    flash(f"Removed {qid.strip().upper()} from paper.", "success")
                return redirect(url_for("paper"))
            except (BlueprintCheckerError, ValueError) as exc:
                flash(str(exc), "error")

        paper_ids = {q.id for q in state["paper"].questions}
        return render_template(
            "paper.html",
            active_page="paper",
            bank_questions=state["bank"].list_questions(),
            paper_questions=state["paper"].questions,
            paper_ids=paper_ids,
            total_marks=state["paper"].total_marks(),
            blueprint=state["blueprint"],
        )

    @app.route("/check")
    def check():
        try:
            result = checker.check(state["paper"], state["blueprint"])
            return render_template(
                "result.html",
                active_page="check",
                result=result,
                blueprint=state["blueprint"],
                paper=state["paper"],
            )
        except BlueprintCheckerError as exc:
            flash(str(exc), "error")
            return redirect(url_for("paper"))

    @app.route("/load-sample", methods=["GET", "POST"])
    def load_sample():
        state["bank"], state["blueprint"], state["paper"] = build_sample_state()
        flash("Sample data reloaded (8 questions, 50-mark blueprint, passing paper Q1-Q5).", "success")
        return redirect(url_for("index"))

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
