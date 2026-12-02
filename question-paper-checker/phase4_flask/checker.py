"""Phase 4 (reused from Phase 3): Validated Checker and Result classes."""

from exceptions import EmptyPaperError
from models import VALID_DIFFICULTIES


class Result:
    """Stores blueprint comparison rows, PASS/FAIL status, and mismatch messages."""

    def __init__(self, rows, passed, mismatches):
        self.rows = rows
        self.passed = passed
        self.mismatches = mismatches

    @property
    def status_label(self):
        return "PASS" if self.passed else "FAIL"


class Checker:
    """Compares a non-empty Paper against a Blueprint."""

    def check(self, paper, blueprint):
        if not paper.questions:
            raise EmptyPaperError("Cannot check an empty paper. Add at least one question.")

        actual_total = paper.total_marks()
        topic_totals = {}
        difficulty_totals = {d: 0 for d in VALID_DIFFICULTIES}

        for q in paper.questions:
            topic_totals[q.topic] = topic_totals.get(q.topic, 0) + q.marks
            difficulty_totals[q.difficulty] = (
                difficulty_totals.get(q.difficulty, 0) + q.marks
            )

        rows = []
        mismatches = []

        total_match = actual_total == blueprint.total
        rows.append(
            {
                "category": "Total",
                "item": "Total",
                "expected": blueprint.total,
                "actual": actual_total,
                "status": "Match" if total_match else "Mismatch",
            }
        )
        if not total_match:
            mismatches.append(f"Total marks: expected {blueprint.total}, found {actual_total}")

        all_topics = sorted(set(blueprint.topics.keys()) | set(topic_totals.keys()))
        for topic in all_topics:
            exp = blueprint.topics.get(topic, 0)
            act = topic_totals.get(topic, 0)
            match = act == exp
            rows.append(
                {
                    "category": "Topic",
                    "item": topic,
                    "expected": exp,
                    "actual": act,
                    "status": "Match" if match else "Mismatch",
                }
            )
            if not match:
                mismatches.append(f"Topic {topic}: expected {exp}, found {act}")

        for diff in VALID_DIFFICULTIES:
            exp = blueprint.difficulties.get(diff, 0)
            act = difficulty_totals.get(diff, 0)
            match = act == exp
            rows.append(
                {
                    "category": "Difficulty",
                    "item": diff,
                    "expected": exp,
                    "actual": act,
                    "status": "Match" if match else "Mismatch",
                }
            )
            if not match:
                mismatches.append(f"Difficulty {diff}: expected {exp}, found {act}")

        return Result(rows=rows, passed=len(mismatches) == 0, mismatches=mismatches)
