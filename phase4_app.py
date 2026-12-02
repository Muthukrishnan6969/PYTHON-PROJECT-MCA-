"""Phase 4: Question Paper Blueprint Checker — Flask Web App.

Reuses Phase 3 validation and blueprint comparison logic from
phase3_error_handling.py with in-memory fictional CS301 sample data.
"""

from __future__ import annotations

import os

from flask import Flask, flash, redirect, render_template, request, url_for

from phase3_error_handling import (
    DIFFICULTIES,
    BlueprintChecker,
    BlueprintCheckerError,
    Question,
    create_sample_environment,
)


def compute_overall_rating(difficulty_actual: dict[str, float]) -> str:
    """Classify overall paper difficulty as Easy, Moderate, or Difficult based on marks."""
    easy = difficulty_actual.get("Easy", 0.0)
    medium = difficulty_actual.get("Medium", 0.0)
    hard = difficulty_actual.get("Hard", 0.0)
    total = easy + medium + hard
    if total <= 0:
        return "Unrated"
    if hard >= easy and hard >= medium:
        return "Difficult"
    if easy > medium and easy > hard:
        return "Easy"
    return "Moderate"


def create_phase4_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = os.environ.get("FLASK_SECRET_KEY", "phase4-blueprint-checker-dev")

    bank, blueprint, paper = create_sample_environment()
    checker = BlueprintChecker()

    @app.route("/")
    def index():
        return redirect(url_for("question_bank"))

    @app.route("/questions", methods=["GET", "POST"])
    def question_bank():
        if request.method == "POST":
            qid = request.form.get("qid", "").strip() or bank.next_suggested_id()
            text = request.form.get("text", "")
            topic = request.form.get("topic", "")
            difficulty = request.form.get("difficulty", "")
            marks = request.form.get("marks", "")

            try:
                question = Question(qid, text, marks, topic, difficulty)
                bank.register(question)
                flash(
                    f"Registered {question.id} ({question.marks:g}m, {question.topic}, {question.difficulty}).",
                    "success",
                )
                return redirect(url_for("question_bank"))
            except BlueprintCheckerError as exc:
                flash(str(exc), "error")
                return render_template(
                    "phase4_questions.html",
                    active_page="questions",
                    questions=bank.all_questions(),
                    blueprint=blueprint,
                    difficulties=DIFFICULTIES,
                    suggested_id=bank.next_suggested_id(),
                    form_data=request.form,
                )

        return render_template(
            "phase4_questions.html",
            active_page="questions",
            questions=bank.all_questions(),
            blueprint=blueprint,
            difficulties=DIFFICULTIES,
            suggested_id=bank.next_suggested_id(),
            form_data={},
        )

    @app.route("/paper", methods=["GET", "POST"])
    def paper_builder():
        if request.method == "POST":
            selected_ids = request.form.getlist("question_ids")
            try:
                paper.assemble_from_ids(bank, selected_ids)
                flash(
                    f"Proposed paper updated ({len(paper.questions)} questions, {paper.total_marks():g} total marks).",
                    "success",
                )
                return redirect(url_for("paper_builder"))
            except BlueprintCheckerError as exc:
                flash(str(exc), "error")

        return render_template(
            "phase4_paper.html",
            active_page="paper",
            questions=bank.all_questions(),
            selected_ids=set(paper.question_ids()),
            selected_questions=paper.questions,
            total_marks=paper.total_marks(),
            blueprint=blueprint,
        )

    @app.route("/report", methods=["GET"])
    def blueprint_report():
        report = checker.compare(paper, blueprint)
        rating = compute_overall_rating(report["difficulty_actual"])
        return render_template(
            "phase4_report.html",
            active_page="report",
            blueprint=blueprint,
            paper=paper,
            report=report,
            overall_rating=rating,
        )

    return app


app = create_phase4_app()

if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "5052"))
    app.run(host=host, port=port, debug=False)
