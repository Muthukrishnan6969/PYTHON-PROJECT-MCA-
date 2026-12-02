"""Pure-Python blueprint evaluation and What-If Question Swap engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence

DIFFICULTIES = ("Easy", "Medium", "Hard")


@dataclass(frozen=True)
class QuestionItem:
    id: int
    text: str
    topic: str
    difficulty: str
    marks: int


@dataclass(frozen=True)
class BlueprintSpec:
    id: int
    name: str
    total_marks: int
    topic_targets: Mapping[str, int]
    difficulty_targets: Mapping[str, int]


def format_gap_status(expected: int, actual: int) -> str:
    """Return 'Match', 'Short by N', or 'Over by N' for a requirement row."""
    diff = actual - expected
    if diff == 0:
        return "Match"
    if diff < 0:
        return f"Short by {-diff}"
    return f"Over by {diff}"


def _build_distribution(
    questions: Sequence[QuestionItem],
    blueprint: BlueprintSpec,
) -> tuple[int, dict[str, int], dict[str, int]]:
    total = sum(q.marks for q in questions)
    topic_actual: dict[str, int] = {t: 0 for t in blueprint.topic_targets}
    diff_actual: dict[str, int] = {d: 0 for d in DIFFICULTIES}
    for d in blueprint.difficulty_targets:
        diff_actual.setdefault(d, 0)

    for q in questions:
        topic_actual[q.topic] = topic_actual.get(q.topic, 0) + q.marks
        diff_actual[q.difficulty] = diff_actual.get(q.difficulty, 0) + q.marks

    return total, topic_actual, diff_actual


def _gap_score(
    topic_actual: Mapping[str, int],
    topic_targets: Mapping[str, int],
    diff_actual: Mapping[str, int],
    diff_targets: Mapping[str, int],
) -> int:
    all_topics = set(topic_targets.keys()) | set(topic_actual.keys())
    all_diffs = set(DIFFICULTIES) | set(diff_targets.keys()) | set(diff_actual.keys())
    topic_gap = sum(abs(topic_actual.get(t, 0) - topic_targets.get(t, 0)) for t in all_topics)
    diff_gap = sum(abs(diff_actual.get(d, 0) - diff_targets.get(d, 0)) for d in all_diffs)
    return topic_gap + diff_gap


def evaluate_paper(
    questions: Sequence[QuestionItem],
    blueprint: BlueprintSpec,
) -> dict:
    """Compare paper questions against a blueprint and return row-by-row results."""
    total_actual, topic_actual, diff_actual = _build_distribution(questions, blueprint)

    total_row = {
        "category": "Total",
        "key": "total",
        "label": "Total Marks",
        "expected": blueprint.total_marks,
        "actual": total_actual,
        "diff": total_actual - blueprint.total_marks,
        "status": format_gap_status(blueprint.total_marks, total_actual),
        "is_match": total_actual == blueprint.total_marks,
    }

    # Topics: blueprint topics first (sorted), then any extra topics in the paper (sorted)
    extra_topics = sorted(t for t in topic_actual if t not in blueprint.topic_targets)
    ordered_topics = sorted(blueprint.topic_targets.keys()) + extra_topics

    topic_rows = []
    for topic in ordered_topics:
        expected = blueprint.topic_targets.get(topic, 0)
        actual = topic_actual.get(topic, 0)
        topic_rows.append(
            {
                "category": "Topic",
                "key": f"topic:{topic}",
                "name": topic,
                "label": topic,
                "expected": expected,
                "actual": actual,
                "diff": actual - expected,
                "status": format_gap_status(expected, actual),
                "is_match": actual == expected,
            }
        )

    difficulty_rows = []
    for diff_name in DIFFICULTIES:
        expected = blueprint.difficulty_targets.get(diff_name, 0)
        actual = diff_actual.get(diff_name, 0)
        difficulty_rows.append(
            {
                "category": "Difficulty",
                "key": f"difficulty:{diff_name}",
                "name": diff_name,
                "label": diff_name,
                "expected": expected,
                "actual": actual,
                "diff": actual - expected,
                "status": format_gap_status(expected, actual),
                "is_match": actual == expected,
            }
        )

    all_rows = [total_row] + topic_rows + difficulty_rows
    meets_blueprint = all(row["is_match"] for row in all_rows)
    gap_score = _gap_score(
        topic_actual,
        blueprint.topic_targets,
        diff_actual,
        blueprint.difficulty_targets,
    )

    return {
        "overall_status": "Meets Blueprint" if meets_blueprint else "Needs Revision",
        "meets_blueprint": meets_blueprint,
        "total_matches": total_row["is_match"],
        "gap_score": gap_score,
        "total_row": total_row,
        "topic_rows": topic_rows,
        "difficulty_rows": difficulty_rows,
        "all_rows": all_rows,
    }


def rank_what_if_swaps(
    paper_questions: Sequence[QuestionItem],
    bank_questions: Iterable[QuestionItem],
    blueprint: BlueprintSpec,
    max_suggestions: int = 3,
) -> list[dict]:
    """Suggest up to max_suggestions one-question swaps that improve the blueprint gap score.

    Only runs when total marks match the blueprint target, but topic or difficulty
    requirements fail. Each replacement must have the exact same marks as the
    outgoing question and come from outside the paper.
    """
    current_eval = evaluate_paper(paper_questions, blueprint)
    if current_eval["meets_blueprint"] or not current_eval["total_matches"]:
        return []

    paper_ids = {q.id for q in paper_questions}
    outside_questions = [q for q in bank_questions if q.id not in paper_ids]
    current_gap = current_eval["gap_score"]

    current_by_key = {row["key"]: row for row in current_eval["all_rows"]}
    suggestions: list[dict] = []

    for idx, outgoing in enumerate(paper_questions):
        for replacement in outside_questions:
            if replacement.marks != outgoing.marks:
                continue

            swapped_questions = list(paper_questions)
            swapped_questions[idx] = replacement
            after_eval = evaluate_paper(swapped_questions, blueprint)
            after_gap = after_eval["gap_score"]
            improvement = current_gap - after_gap

            if improvement <= 0:
                continue

            after_by_key = {row["key"]: row for row in after_eval["all_rows"]}
            all_keys = list(current_by_key.keys())
            for k in after_by_key:
                if k not in current_by_key:
                    all_keys.append(k)

            affected_rows = []
            worsened_count = 0
            for key in all_keys:
                if key == "total":
                    continue
                cur_row = current_by_key.get(key)
                aft_row = after_by_key.get(key)
                expected = (cur_row or aft_row)["expected"]
                cur_actual = cur_row["actual"] if cur_row else 0
                aft_actual = aft_row["actual"] if aft_row else 0

                if cur_actual == aft_actual:
                    continue

                cur_abs = abs(cur_actual - expected)
                aft_abs = abs(aft_actual - expected)
                worsened = aft_abs > cur_abs
                if worsened:
                    worsened_count += 1

                affected_rows.append(
                    {
                        "key": key,
                        "category": (cur_row or aft_row)["category"],
                        "label": (cur_row or aft_row)["label"],
                        "expected": expected,
                        "current": cur_actual,
                        "after": aft_actual,
                        "current_status": format_gap_status(expected, cur_actual),
                        "after_status": format_gap_status(expected, aft_actual),
                        "worsened": worsened,
                        "improved": aft_abs < cur_abs,
                    }
                )

            fixes_all = after_eval["meets_blueprint"]
            suggestions.append(
                {
                    "outgoing": outgoing,
                    "replacement": replacement,
                    "current_gap": current_gap,
                    "after_gap": after_gap,
                    "improvement": improvement,
                    "fixes_all": fixes_all,
                    "label": "Fixes all mismatches" if fixes_all else "Partial improvement",
                    "worsened_count": worsened_count,
                    "affected_rows": affected_rows,
                    "after_rows": {row["key"]: row for row in after_eval["all_rows"]},
                }
            )

    suggestions.sort(
        key=lambda s: (
            -s["improvement"],
            not s["fixes_all"],
            s["worsened_count"],
            s["outgoing"].id,
            s["replacement"].id,
        )
    )
    return suggestions[:max_suggestions]
