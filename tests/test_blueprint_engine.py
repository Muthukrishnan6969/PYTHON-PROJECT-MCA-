"""Tests for pure-Python blueprint engine, Flask routes, and SQLite persistence."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from blueprint_engine import (
    BlueprintSpec,
    QuestionItem,
    evaluate_paper,
    rank_what_if_swaps,
)


def _sample_blueprint() -> BlueprintSpec:
    return BlueprintSpec(
        id=1,
        name="Midterm",
        total_marks=50,
        topic_targets={"Databases": 20, "Networking": 30},
        difficulty_targets={"Easy": 15, "Medium": 25, "Hard": 10},
    )


def test_evaluate_paper_treats_missing_blueprint_topic_as_zero():
    bp = _sample_blueprint()
    questions = [
        QuestionItem(1, "Q1", "Databases", "Easy", 15),
        QuestionItem(2, "Q2", "Networking", "Medium", 25),
        QuestionItem(3, "Q3", "Security", "Hard", 10),
    ]
    result = evaluate_paper(questions, bp)
    assert result["overall_status"] == "Needs Revision"
    assert result["total_matches"] is True

    by_key = {r["key"]: r for r in result["all_rows"]}
    assert by_key["topic:Security"]["expected"] == 0
    assert by_key["topic:Security"]["actual"] == 10
    assert by_key["topic:Security"]["status"] == "Over by 10"
    assert by_key["topic:Databases"]["status"] == "Short by 5"
    assert by_key["topic:Networking"]["status"] == "Short by 5"


def test_rank_what_if_swaps_highlights_worsened_requirement_and_limits_to_three():
    bp = _sample_blueprint()
    # Current: DB 15, Net 35; Easy 15, Med 25, Hard 10 (total 50, gap = 10)
    paper_qs = [
        QuestionItem(1, "DB Easy 5", "Databases", "Easy", 5),
        QuestionItem(2, "DB Hard 10", "Databases", "Hard", 10),
        QuestionItem(3, "Net Easy 10", "Networking", "Easy", 10),
        QuestionItem(4, "Net Med 10a", "Networking", "Medium", 10),
        QuestionItem(5, "Net Med 10b", "Networking", "Medium", 10),
        QuestionItem(6, "Net Med 5", "Networking", "Medium", 5),
    ]
    # Unused:
    # - id=7: DB Med 5 -> fixes all (gap 10 -> 0, improvement 10)
    # - id=8: DB Hard 5 -> DB 20 (ok), Net 30 (ok), Med 20 (short 5, worse!), Hard 15 (over 5, worse!) -> gap 10 (no improvement, excluded!)
    # - id=9: Net Easy 5 -> no topic change, worsens diff -> excluded!
    # - id=10: DB Med 10 -> DB 25 (+5), Net 25 (-5) -> gap 10 (no improvement, excluded!)
    # - id=11: DB Med 5 (extra) -> fixes all
    bank = paper_qs + [
        QuestionItem(7, "DB Med 5", "Databases", "Medium", 5),
        QuestionItem(8, "DB Hard 5", "Databases", "Hard", 5),
        QuestionItem(9, "Net Easy 5", "Networking", "Easy", 5),
        QuestionItem(10, "DB Med 10", "Databases", "Medium", 10),
        QuestionItem(11, "DB Med 5b", "Databases", "Medium", 5),
    ]
    swaps = rank_what_if_swaps(paper_qs, bank, bp, max_suggestions=3)
    assert len(swaps) == 2
    assert swaps[0]["fixes_all"] is True
    assert swaps[0]["label"] == "Fixes all mismatches"
    assert swaps[0]["improvement"] == 10


def test_rank_what_if_swaps_partial_improvement_with_worsened_flag():
    bp = BlueprintSpec(
        id=2,
        name="Partial Test",
        total_marks=30,
        topic_targets={"Databases": 20, "Networking": 10},
        difficulty_targets={"Easy": 10, "Medium": 20, "Hard": 0},
    )
    # Current: DB 10 (short 10), Net 20 (over 10), Easy 10 (match), Med 20 (match) -> gap = 20
    paper_qs = [
        QuestionItem(1, "DB Easy 10", "Databases", "Easy", 10),
        QuestionItem(2, "Net Med 10a", "Networking", "Medium", 10),
        QuestionItem(3, "Net Med 10b", "Networking", "Medium", 10),
    ]
    # Swap Net Med 10 -> DB Easy 10:
    # DB 20 (match, -10), Net 10 (match, -10), Easy 20 (+10, worse!), Med 10 (-10, worse!) -> gap 20 (not improving).
    # Swap Net Med 10 -> DB Hard 5? Not same marks.
    # Let's make DB 5, Net 25 (gap = 15+15=30) with 5-mark swap:
    bp2 = BlueprintSpec(
        id=3,
        name="Partial",
        total_marks=25,
        topic_targets={"Databases": 15, "Networking": 10, "Security": 0},
        difficulty_targets={"Easy": 10, "Medium": 15, "Hard": 0},
    )
    # Paper: DB 5 (short 10), Net 20 (over 10); Easy 10 (match), Med 15 (match). gap = 20
    p2 = [
        QuestionItem(1, "DB Easy 5", "Databases", "Easy", 5),
        QuestionItem(2, "Net Easy 5", "Networking", "Easy", 5),
        QuestionItem(3, "Net Med 15", "Networking", "Medium", 15),
    ]
    # Unused: DB Easy 15 -> swap with Net Med 15:
    # DB 20 (over 5, was short 10 -> gap 10->5), Net 5 (short 5, was over 10 -> gap 10->5),
    # Easy 25 (over 15, was match -> worse!), Med 0 (short 15, was match -> worse!). Wait gap = 5+5+15+15=40.
    # Instead: Net 10, DB 5, Security 10 (total 25): DB short 10, Net match, Sec over 10 (gap 20).
    # Swap Sec Med 10 -> DB Easy 10: DB 15 (match, -10), Sec 0 (match, -10), Easy 20 (over 10, +10 worse), Med 5 (short 10, +10 worse) -> 20.
    # Use 5-mark swap when DB is short 10, Sec over 10, Easy short 5, Med over 5 (gap = 30):
    p3 = [
        QuestionItem(1, "DB Easy 5", "Databases", "Easy", 5),
        QuestionItem(2, "Net Med 10", "Networking", "Medium", 10),
        QuestionItem(3, "Sec Med 10", "Security", "Medium", 10),
    ]
    # Current: DB 5 (short 10), Net 10 (match), Sec 10 (over 10), Easy 5 (short 5), Med 20 (over 5). Gap = 10+10+5+5 = 30.
    # Unused: DB Hard 10 -> swap with Sec Med 10:
    # DB 15 (match, gap -10), Sec 0 (match, gap -10), Med 10 (short 5, gap 5->5), Hard 10 (over 10, worse! gap 0->10).
    # After gap = 0 + 0 + 0 + 5 + 10 = 15 (improvement = 15 > 0!).
    bank3 = p3 + [QuestionItem(4, "DB Hard 10", "Databases", "Hard", 10)]
    swaps = rank_what_if_swaps(p3, bank3, bp2)
    assert len(swaps) == 1
    assert swaps[0]["label"] == "Partial improvement"
    assert swaps[0]["worsened_count"] >= 1
    worsened_labels = {r["label"] for r in swaps[0]["affected_rows"] if r["worsened"]}
    assert "Hard" in worsened_labels


def test_demo_workflow_and_persistence(tmp_path):
    db_file = tmp_path / "test_studio.db"
    app = create_app(db_path=db_file)
    client = app.test_client()

    # 1. Seeded demo starts at Needs Revision
    res = client.get("/papers/1/results")
    assert res.status_code == 200
    html = res.get_data(as_text=True)
    assert "Needs Revision" in html
    assert "Fixes all mismatches" in html
    assert "Short by 5" in html
    assert "Over by 5" in html

    # 2. Apply the seeded 5-mark Medium Networking -> 5-mark Medium Databases swap
    # Find the outgoing/replacement ids from the rendered hidden form
    import re

    out_match = re.search(r'name="outgoing_id"\s+value="(\d+)"', html)
    rep_match = re.search(r'name="replacement_id"\s+value="(\d+)"', html)
    assert out_match and rep_match

    post_res = client.post(
        "/papers/1/apply-swap",
        data={"outgoing_id": out_match.group(1), "replacement_id": rep_match.group(1)},
        follow_redirects=True,
    )
    assert post_res.status_code == 200
    after_html = post_res.get_data(as_text=True)
    assert "Meets Blueprint" in after_html

    # 3. Simulate app restart by creating a new Flask app instance on the same SQLite file
    restarted_app = create_app(db_path=db_file)
    restarted_client = restarted_app.test_client()
    persisted_res = restarted_client.get("/papers/1/results")
    assert persisted_res.status_code == 200
    assert "Meets Blueprint" in persisted_res.get_data(as_text=True)


def test_server_side_validation(tmp_path):
    db_file = tmp_path / "validation.db"
    app = create_app(db_path=db_file)
    client = app.test_client()

    # Invalid blueprint sums
    res = client.post(
        "/blueprints/save",
        data={
            "name": "Bad Blueprint",
            "total_marks": "50",
            "topic_name": ["Databases", "Networking"],
            "topic_marks": ["10", "10"],
            "diff_Easy": "15",
            "diff_Medium": "25",
            "diff_Hard": "10",
        },
        follow_redirects=True,
    )
    assert "must equal Total Marks (50)" in res.get_data(as_text=True)

    # Invalid question marks
    q_res = client.post(
        "/questions/save",
        data={"text": "Test Q", "topic": "Databases", "difficulty": "Easy", "marks": "0"},
        follow_redirects=True,
    )
    assert "positive whole number" in q_res.get_data(as_text=True)
