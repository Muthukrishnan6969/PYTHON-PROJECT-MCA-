"""Tests for Phase 4 Flask web app reusing Phase 3 validation and comparison."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from phase4_app import create_phase4_app


def test_phase4_question_bank_validation_and_registration():
    app = create_phase4_app()
    client = app.test_client()

    # Duplicate ID rejected
    dup_res = client.post(
        "/questions",
        data={
            "qid": "Q1",
            "text": "Duplicate question",
            "topic": "Databases",
            "difficulty": "Easy",
            "marks": "5",
        },
        follow_redirects=True,
    )
    assert "already registered" in dup_res.get_data(as_text=True)

    # Invalid topic (digits/symbols) rejected
    bad_topic = client.post(
        "/questions",
        data={
            "qid": "Q8",
            "text": "Valid question",
            "topic": "Databases101",
            "difficulty": "Easy",
            "marks": "5",
        },
        follow_redirects=True,
    )
    assert "letters and spaces only" in bad_topic.get_data(as_text=True)

    # Valid question with decimal marks accepted
    ok_res = client.post(
        "/questions",
        data={
            "qid": "Q8",
            "text": "Explain deadlock conditions.",
            "topic": "Operating Systems",
            "difficulty": "Medium",
            "marks": "2.5",
        },
        follow_redirects=True,
    )
    html = ok_res.get_data(as_text=True)
    assert "Registered Q8" in html
    assert "Operating Systems" in html


def test_phase4_two_demo_cases_and_paper_validation():
    app = create_phase4_app()
    client = app.test_client()

    # Case 1: Default Q1-Q6 totals 50, Databases 15/20, Networking 35/30 -> differences
    res1 = client.get("/report")
    assert res1.status_code == 200
    html1 = res1.get_data(as_text=True)
    assert "Blueprint Differences Found" in html1
    assert "Short by 5" in html1
    assert "Over by 5" in html1
    assert "Moderate" in html1

    # Invalid empty selection rejected
    empty_res = client.post("/paper", data={}, follow_redirects=True)
    assert "Select at least one question" in empty_res.get_data(as_text=True)

    # Case 2: Replace Q6 with Q7 -> full blueprint match
    client.post(
        "/paper",
        data={"question_ids": ["Q1", "Q2", "Q3", "Q4", "Q5", "Q7"]},
        follow_redirects=True,
    )
    res2 = client.get("/report")
    assert res2.status_code == 200
    html2 = res2.get_data(as_text=True)
    assert "Paper Matches Blueprint" in html2
