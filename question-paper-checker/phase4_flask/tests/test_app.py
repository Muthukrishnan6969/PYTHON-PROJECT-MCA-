"""Phase 4 tests using Flask test_client."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app


def test_add_question_and_duplicate_error():
    app = create_app()
    client = app.test_client()

    # Add valid question
    res_ok = client.post(
        "/questions",
        data={
            "qid": "Q9",
            "text": "Explain Python decorators.",
            "topic": "Python",
            "difficulty": "Medium",
            "marks": "5",
        },
        follow_redirects=True,
    )
    assert res_ok.status_code == 200
    assert "Registered question Q9" in res_ok.get_data(as_text=True)

    # Duplicate ID rejected
    res_dup = client.post(
        "/questions",
        data={
            "qid": "Q1",
            "text": "Duplicate",
            "topic": "Python",
            "difficulty": "Easy",
            "marks": "5",
        },
        follow_redirects=True,
    )
    assert "already registered" in res_dup.get_data(as_text=True)


def test_pass_and_fail_results():
    app = create_app()
    client = app.test_client()

    # Default sample paper (Q1-Q5) gives PASS
    res_pass = client.get("/check")
    assert res_pass.status_code == 200
    assert "PASS" in res_pass.get_data(as_text=True)

    # Remove Q5 and add Q7 -> FAIL with Topic SQL mismatch
    client.post("/paper", data={"action": "remove", "qid": "Q5"}, follow_redirects=True)
    client.post("/paper", data={"action": "add", "qid": "Q7"}, follow_redirects=True)

    res_fail = client.get("/check")
    html = res_fail.get_data(as_text=True)
    assert res_fail.status_code == 200
    assert "FAIL" in html
    assert "Topic SQL: expected 20, found 15" in html
