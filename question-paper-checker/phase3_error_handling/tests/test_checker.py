"""Phase 3 tests: normal, boundary, and failure cases."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checker import Checker
from exceptions import (
    DuplicateQuestionError,
    EmptyPaperError,
    InvalidBlueprintError,
    InvalidDifficultyError,
    InvalidMarksError,
    QuestionNotFoundError,
)
from main import load_sample_data
from models import Blueprint, Paper, Question, QuestionBank


def test_normal_valid_paper_passes():
    _, blueprint, paper = load_sample_data()
    result = Checker().check(paper, blueprint)
    assert result.status_label == "PASS"
    assert result.mismatches == []


def test_boundary_marks_one_and_zero():
    q_min = Question("Q1", "One mark question", 1, "Python", "Easy")
    assert q_min.marks == 1

    with pytest.raises(InvalidMarksError):
        Question("Q2", "Zero mark question", 0, "Python", "Easy")


def test_boundary_exact_one_below_and_one_above():
    bp = Blueprint(10, {"Python": 10}, {"Easy": 10, "Medium": 0, "Hard": 0})
    checker = Checker()

    p_exact = Paper()
    p_exact.add_question(Question("Q1", "Exact", 10, "Python", "Easy"))
    assert checker.check(p_exact, bp).status_label == "PASS"

    p_below = Paper()
    p_below.add_question(Question("Q1", "Nine", 9, "Python", "Easy"))
    res_below = checker.check(p_below, bp)
    assert res_below.status_label == "FAIL"
    assert "Total marks: expected 10, found 9" in res_below.mismatches

    p_above = Paper()
    p_above.add_question(Question("Q1", "Ten", 10, "Python", "Easy"))
    p_above.add_question(Question("Q2", "One", 1, "Python", "Easy"))
    res_above = checker.check(p_above, bp)
    assert res_above.status_label == "FAIL"
    assert "Total marks: expected 10, found 11" in res_above.mismatches


def test_failure_duplicate_id_and_missing_id():
    bank = QuestionBank()
    q1 = Question("Q1", "First", 5, "Python", "Easy")
    bank.add_question(q1)

    with pytest.raises(DuplicateQuestionError):
        bank.add_question(Question("q1", "Duplicate", 5, "SQL", "Easy"))

    with pytest.raises(QuestionNotFoundError):
        bank.get_question("Q999")


def test_failure_invalid_marks_and_difficulty():
    with pytest.raises(InvalidMarksError):
        Question("Q1", "Negative", -5, "Python", "Easy")
    with pytest.raises(InvalidMarksError):
        Question("Q1", "Non-numeric", "ten", "Python", "Easy")
    with pytest.raises(InvalidDifficultyError):
        Question("Q1", "Bad diff", 5, "Python", "Expert")


def test_failure_blueprint_totals_mismatch():
    with pytest.raises(InvalidBlueprintError):
        Blueprint(50, {"Python": 10, "SQL": 10}, {"Easy": 20, "Medium": 20, "Hard": 10})
    with pytest.raises(InvalidBlueprintError):
        Blueprint(50, {"Python": 30, "SQL": 20}, {"Easy": 10, "Medium": 10, "Hard": 10})


def test_failure_topic_mismatch_difficulty_mismatch_and_empty_paper():
    bank, blueprint, paper = load_sample_data()
    checker = Checker()

    # Replace Q5 (SQL, Medium, 10) with Q7 (SQL, Easy, 5) -> topic & difficulty mismatch
    paper.remove_question("Q5")
    paper.add_question(bank.get_question("Q7"))
    res = checker.check(paper, blueprint)
    assert res.status_label == "FAIL"
    assert "Topic SQL: expected 20, found 15" in res.mismatches
    assert "Difficulty Easy: expected 20, found 25" in res.mismatches

    # Removing missing question raises QuestionNotFoundError
    with pytest.raises(QuestionNotFoundError):
        paper.remove_question("Q999")

    # Checking empty paper raises EmptyPaperError
    with pytest.raises(EmptyPaperError):
        checker.check(Paper(), blueprint)
