"""Tests for Phase 3 error handling, boundary cases, and blueprint comparison."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from phase3_error_handling import (
    Blueprint,
    BlueprintChecker,
    BlueprintTotalMismatchError,
    DuplicateQuestionError,
    DuplicateSelectionError,
    Question,
    QuestionBank,
    QuestionNotFoundError,
    QuestionPaper,
    ValidationError,
    create_sample_environment,
)


def test_normal_sample_mismatch_then_match():
    bank, blueprint, paper = create_sample_environment()
    checker = BlueprintChecker()

    # Q1-Q6: total 50, Databases 15 (short 5), Networking 35 (over 5)
    report1 = checker.compare(paper, blueprint)
    assert report1["all_match"] is False
    by_item = {r["item"]: r for r in report1["rows"]}
    assert by_item["Total Marks"]["status"] == "Match"
    assert by_item["Databases"]["status"] == "Short by 5"
    assert by_item["Networking"]["status"] == "Over by 5"

    # Replace Q6 with Q7 -> full match
    paper.assemble_from_ids(bank, ["Q1", "Q2", "Q3", "Q4", "Q5", "Q7"])
    report2 = checker.compare(paper, blueprint)
    assert report2["all_match"] is True


def test_boundary_decimal_marks_and_zero_blueprint_targets():
    bp = Blueprint(
        name="Zero & Decimal Blueprint",
        total_marks=5.5,
        topic_targets={"Data Structures": 5.5, "Operating Systems": 0},
        difficulty_targets={"Easy": 2.5, "Medium": 3.0, "Hard": 0},
    )
    bank = QuestionBank()
    bank.register(Question("Q1", "Short trace", 2.5, "Data Structures", "Easy"))
    bank.register(Question("Q2", "Tree traversal", "3.0", "Data Structures", "Medium"))

    paper = QuestionPaper()
    paper.assemble_from_ids(bank, ["Q1", "Q2"])
    report = BlueprintChecker().compare(paper, bp)
    assert report["all_match"] is True


@pytest.mark.parametrize(
    "bad_topic",
    ["Databases101", "Net-working", "AI_ML", "   ", "C++", "Databases!"],
)
def test_reject_invalid_topics(bad_topic):
    with pytest.raises(ValidationError):
        Question("Q99", "Valid text", 5, bad_topic, "Easy")


@pytest.mark.parametrize("bad_marks", [0, -5, -0.5, "abc", "", float("nan"), True])
def test_reject_non_positive_or_invalid_marks(bad_marks):
    with pytest.raises(ValidationError):
        Question("Q99", "Valid text", bad_marks, "Databases", "Easy")


def test_reject_duplicate_question_id():
    bank = QuestionBank()
    bank.register(Question("Q1", "First", 5, "Databases", "Easy"))
    with pytest.raises(DuplicateQuestionError):
        bank.register(Question("q1", "Duplicate", 5, "Databases", "Easy"))


def test_reject_missing_question_and_duplicate_selection():
    bank, _, paper = create_sample_environment()
    with pytest.raises(QuestionNotFoundError):
        paper.assemble_from_ids(bank, ["Q1", "Q999"])
    with pytest.raises(DuplicateSelectionError):
        paper.assemble_from_ids(bank, ["Q1", "Q1"])


def test_reject_inconsistent_blueprint_totals():
    with pytest.raises(BlueprintTotalMismatchError):
        Blueprint(
            name="Bad Topics Sum",
            total_marks=50,
            topic_targets={"Databases": 10, "Networking": 20},
            difficulty_targets={"Easy": 15, "Medium": 25, "Hard": 10},
        )
    with pytest.raises(BlueprintTotalMismatchError):
        Blueprint(
            name="Bad Difficulty Sum",
            total_marks=50,
            topic_targets={"Databases": 20, "Networking": 30},
            difficulty_targets={"Easy": 10, "Medium": 10, "Hard": 10},
        )
