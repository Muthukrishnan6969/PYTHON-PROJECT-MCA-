"""Phase 3: Question Paper Blueprint Checker (Error Handling & Validation).

Builds on the Phase 2 OOP model with strict validation:
- Reject topic names containing anything other than letters and spaces.
- Accept only positive numeric question marks, including decimals.
- Allow zero for individual blueprint targets.
- Handle missing questions, duplicate IDs, duplicate selections, and
  inconsistent blueprint totals with clear exceptions.
"""

from __future__ import annotations

import math
import re

DIFFICULTIES = ("Easy", "Medium", "Hard")
TOPIC_PATTERN = re.compile(r"^[A-Za-z ]+$")


class BlueprintCheckerError(Exception):
    """Base exception for Blueprint Checker validation and domain errors."""


class ValidationError(BlueprintCheckerError):
    """Raised when a field value fails format or range validation."""


class DuplicateQuestionError(BlueprintCheckerError):
    """Raised when registering a question with an ID that already exists."""


class QuestionNotFoundError(BlueprintCheckerError):
    """Raised when referencing a question ID that is not registered."""


class DuplicateSelectionError(BlueprintCheckerError):
    """Raised when assembling a paper with duplicate question IDs."""


class BlueprintTotalMismatchError(BlueprintCheckerError):
    """Raised when topic or difficulty targets do not sum to total_marks."""


def validate_question_id(qid: str) -> str:
    if not isinstance(qid, str) or not qid.strip():
        raise ValidationError("Question ID cannot be empty.")
    return qid.strip().upper()


def validate_question_text(text: str) -> str:
    if not isinstance(text, str) or not text.strip():
        raise ValidationError("Question text cannot be empty.")
    return text.strip()


def validate_topic(topic: str) -> str:
    if not isinstance(topic, str):
        raise ValidationError("Topic must be a text string.")
    cleaned = topic.strip()
    if not cleaned or not TOPIC_PATTERN.fullmatch(cleaned):
        raise ValidationError(
            "Topic must contain letters and spaces only (no digits or symbols)."
        )
    return " ".join(cleaned.split())


def validate_difficulty(difficulty: str) -> str:
    if not isinstance(difficulty, str):
        raise ValidationError("Difficulty must be Easy, Medium, or Hard.")
    normalized = difficulty.strip().capitalize()
    if normalized not in DIFFICULTIES:
        raise ValidationError("Difficulty must be Easy, Medium, or Hard.")
    return normalized


def validate_positive_marks(marks: int | float | str) -> float:
    if isinstance(marks, bool):
        raise ValidationError("Marks must be a positive number, not a boolean.")
    try:
        value = float(marks)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Marks must be a positive number (decimals allowed).") from exc
    if not math.isfinite(value) or value <= 0:
        raise ValidationError("Marks must be greater than 0.")
    return round(value, 4)


def validate_non_negative_target(target: int | float | str, label: str) -> float:
    if isinstance(target, bool):
        raise ValidationError(f"Target for '{label}' must be a number.")
    try:
        value = float(target)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"Target for '{label}' must be a valid number.") from exc
    if not math.isfinite(value) or value < 0:
        raise ValidationError(f"Target for '{label}' cannot be negative.")
    return round(value, 4)


class Question:
    """Validated assessment question."""

    def __init__(
        self,
        qid: str,
        text: str,
        marks: int | float | str,
        topic: str,
        difficulty: str,
    ):
        self.id = validate_question_id(qid)
        self.text = validate_question_text(text)
        self.marks = validate_positive_marks(marks)
        self.topic = validate_topic(topic)
        self.difficulty = validate_difficulty(difficulty)


class Blueprint:
    """Validated blueprint allowing 0 for individual targets and enforcing consistent totals."""

    def __init__(
        self,
        name: str,
        total_marks: int | float | str,
        topic_targets: dict[str, int | float | str],
        difficulty_targets: dict[str, int | float | str],
    ):
        if not isinstance(name, str) or not name.strip():
            raise ValidationError("Blueprint name cannot be empty.")
        self.name = name.strip()
        self.total_marks = validate_positive_marks(total_marks)

        if not topic_targets:
            raise ValidationError("Blueprint must include at least one topic target.")

        validated_topics: dict[str, float] = {}
        for raw_topic, raw_target in topic_targets.items():
            clean_topic = validate_topic(raw_topic)
            if clean_topic in validated_topics:
                raise ValidationError(f"Duplicate topic '{clean_topic}' in blueprint.")
            validated_topics[clean_topic] = validate_non_negative_target(raw_target, clean_topic)

        validated_diffs: dict[str, float] = {}
        for diff_name in DIFFICULTIES:
            raw_target = difficulty_targets.get(diff_name, 0)
            validated_diffs[diff_name] = validate_non_negative_target(raw_target, diff_name)

        topic_sum = round(sum(validated_topics.values()), 4)
        diff_sum = round(sum(validated_diffs.values()), 4)
        if not math.isclose(topic_sum, self.total_marks, abs_tol=1e-6):
            raise BlueprintTotalMismatchError(
                f"Topic targets sum to {topic_sum:g}, which does not match total marks ({self.total_marks:g})."
            )
        if not math.isclose(diff_sum, self.total_marks, abs_tol=1e-6):
            raise BlueprintTotalMismatchError(
                f"Difficulty targets sum to {diff_sum:g}, which does not match total marks ({self.total_marks:g})."
            )

        self.topic_targets = validated_topics
        self.difficulty_targets = validated_diffs


class QuestionBank:
    """Manages registered questions and rejects duplicate IDs."""

    def __init__(self):
        self._questions: dict[str, Question] = {}

    def register(self, question: Question) -> None:
        if question.id in self._questions:
            raise DuplicateQuestionError(f"Question ID '{question.id}' is already registered.")
        self._questions[question.id] = question

    def get(self, qid: str) -> Question:
        clean_id = validate_question_id(qid)
        if clean_id not in self._questions:
            raise QuestionNotFoundError(f"Question ID '{clean_id}' was not found in the bank.")
        return self._questions[clean_id]

    def find_optional(self, qid: str) -> Question | None:
        clean_id = qid.strip().upper()
        return self._questions.get(clean_id)

    def all_questions(self) -> list[Question]:
        return list(self._questions.values())

    def next_suggested_id(self) -> str:
        num = len(self._questions) + 1
        while f"Q{num}" in self._questions:
            num += 1
        return f"Q{num}"


class QuestionPaper:
    """Proposed paper composed of unique registered questions."""

    def __init__(self, questions: list[Question] | None = None):
        self.questions: list[Question] = []
        if questions is not None:
            self.set_questions(questions)

    def set_questions(self, questions: list[Question]) -> None:
        seen: set[str] = set()
        for q in questions:
            if q.id in seen:
                raise DuplicateSelectionError(
                    f"Duplicate question '{q.id}' cannot be selected twice in the same paper."
                )
            seen.add(q.id)
        self.questions = list(questions)

    def assemble_from_ids(self, bank: QuestionBank, question_ids: list[str]) -> None:
        if not question_ids:
            raise ValidationError("Select at least one question to assemble a paper.")
        selected: list[Question] = []
        seen: set[str] = set()
        for raw_id in question_ids:
            q = bank.get(raw_id)
            if q.id in seen:
                raise DuplicateSelectionError(
                    f"Duplicate selection: question '{q.id}' was selected more than once."
                )
            seen.add(q.id)
            selected.append(q)
        self.questions = selected

    def question_ids(self) -> list[str]:
        return [q.id for q in self.questions]

    def total_marks(self) -> float:
        return round(sum(q.marks for q in self.questions), 4)


class BlueprintChecker:
    """Compares a QuestionPaper against a Blueprint."""

    @staticmethod
    def format_difference(expected: float, actual: float) -> str:
        diff = round(actual - expected, 4)
        if math.isclose(diff, 0.0, abs_tol=1e-6):
            return "Match"
        if diff < 0:
            return f"Short by {-diff:g}"
        return f"Over by {diff:g}"

    def compare(self, paper: QuestionPaper, blueprint: Blueprint) -> dict:
        actual_total = paper.total_marks()

        topic_actual: dict[str, float] = {t: 0.0 for t in blueprint.topic_targets}
        for q in paper.questions:
            topic_actual[q.topic] = round(topic_actual.get(q.topic, 0.0) + q.marks, 4)

        diff_actual: dict[str, float] = {d: 0.0 for d in DIFFICULTIES}
        for q in paper.questions:
            diff_actual[q.difficulty] = round(diff_actual.get(q.difficulty, 0.0) + q.marks, 4)

        rows = [
            {
                "category": "Total",
                "item": "Total Marks",
                "expected": blueprint.total_marks,
                "actual": actual_total,
                "diff_value": round(actual_total - blueprint.total_marks, 4),
                "status": self.format_difference(blueprint.total_marks, actual_total),
                "is_match": math.isclose(actual_total, blueprint.total_marks, abs_tol=1e-6),
            }
        ]

        for topic in sorted(set(blueprint.topic_targets.keys()) | set(topic_actual.keys())):
            exp = blueprint.topic_targets.get(topic, 0.0)
            act = topic_actual.get(topic, 0.0)
            rows.append(
                {
                    "category": "Topic",
                    "item": topic,
                    "expected": exp,
                    "actual": act,
                    "diff_value": round(act - exp, 4),
                    "status": self.format_difference(exp, act),
                    "is_match": math.isclose(act, exp, abs_tol=1e-6),
                }
            )

        for diff_name in DIFFICULTIES:
            exp = blueprint.difficulty_targets.get(diff_name, 0.0)
            act = diff_actual.get(diff_name, 0.0)
            rows.append(
                {
                    "category": "Difficulty",
                    "item": diff_name,
                    "expected": exp,
                    "actual": act,
                    "diff_value": round(act - exp, 4),
                    "status": self.format_difference(exp, act),
                    "is_match": math.isclose(act, exp, abs_tol=1e-6),
                }
            )

        all_match = all(r["is_match"] for r in rows)
        return {
            "rows": rows,
            "all_match": all_match,
            "difficulty_actual": diff_actual,
        }


def create_sample_environment() -> tuple[QuestionBank, Blueprint, QuestionPaper]:
    """Build preloaded fictional CS301 data with Phase 3 validation."""
    blueprint = Blueprint(
        name="CS301 Sample Midterm Blueprint",
        total_marks=50,
        topic_targets={"Databases": 20, "Networking": 30},
        difficulty_targets={"Easy": 15, "Medium": 25, "Hard": 10},
    )

    bank = QuestionBank()
    samples = [
        Question("Q1", "Define 1NF, 2NF, and 3NF with a short table example.", 5, "Databases", "Easy"),
        Question("Q2", "Trace B+ tree insertion and page split costs.", 10, "Databases", "Hard"),
        Question("Q3", "Compare TCP and UDP headers with two use cases each.", 10, "Networking", "Easy"),
        Question("Q4", "Calculate subnet masks for a /26 CIDR block.", 10, "Networking", "Medium"),
        Question("Q5", "Explain ARP resolution and switch MAC learning.", 10, "Networking", "Medium"),
        Question("Q6", "Trace TCP slow start and fast recovery window changes.", 5, "Networking", "Medium"),
        Question("Q7", "Write an SQL query using window functions to rank scores.", 5, "Databases", "Medium"),
    ]
    for q in samples:
        bank.register(q)

    paper = QuestionPaper()
    paper.assemble_from_ids(bank, ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"])
    return bank, blueprint, paper


class ValidatedBlueprintApp:
    """Terminal menu controller for Phase 3 with full exception handling."""

    def __init__(self):
        self.bank, self.blueprint, self.paper = create_sample_environment()
        self.checker = BlueprintChecker()

    def display_questions(self) -> None:
        print("\n--- Registered Question Bank ---")
        for q in self.bank.all_questions():
            print(f"  {q.id:<4} | {q.marks:>5g}m | {q.topic:<14} | {q.difficulty:<6} | {q.text}")

    def handle_register_question(self) -> None:
        print("\n=== 1. Register a Question ===")
        suggested = self.bank.next_suggested_id()
        qid = input(f"Question ID (press Enter for {suggested}): ").strip() or suggested
        text = input("Question text: ")
        topic = input("Topic (letters and spaces only): ")
        difficulty = input("Difficulty (Easy / Medium / Hard): ")
        marks = input("Marks (positive number, decimals allowed): ")

        try:
            q = Question(qid, text, marks, topic, difficulty)
            self.bank.register(q)
            print(f"Registered {q.id}: {q.marks:g}m, {q.topic}, {q.difficulty}.")
        except BlueprintCheckerError as exc:
            print(f"Error: {exc}")

    def handle_assemble_paper(self) -> None:
        print("\n=== 2. Assemble Proposed Paper ===")
        self.display_questions()
        print(f"\nCurrent paper selection: {', '.join(self.paper.question_ids())}")
        raw = input("Enter question IDs separated by commas: ").strip()
        if not raw:
            print("No changes made.")
            return

        ids = [token.strip() for token in raw.split(",") if token.strip()]
        try:
            self.paper.assemble_from_ids(self.bank, ids)
            print(
                f"Proposed paper updated ({len(self.paper.questions)} questions, "
                f"{self.paper.total_marks():g} marks): {', '.join(self.paper.question_ids())}"
            )
        except BlueprintCheckerError as exc:
            print(f"Error: {exc}")

    def handle_compare(self) -> None:
        print("\n=== 3. Blueprint Comparison Report ===")
        print(f"Blueprint: {self.blueprint.name}")
        print(f"Selected Questions: {', '.join(self.paper.question_ids())}")
        report = self.checker.compare(self.paper, self.blueprint)

        print("\nCategory     | Item         | Expected | Actual | Status")
        print("-" * 64)
        for row in report["rows"]:
            print(
                f"{row['category']:<12} | {row['item']:<12} | "
                f"{row['expected']:>8g} | {row['actual']:>6g} | {row['status']}"
            )
        print("-" * 64)
        if report["all_match"]:
            print("Result: Paper MATCHES the blueprint!")
        else:
            print("Result: Paper has DIFFERENCES from the blueprint.")

    def run(self) -> None:
        while True:
            print("\n========================================")
            print(" Question Paper Blueprint Checker (P3)")
            print("========================================")
            print("1. Register a question")
            print("2. Assemble proposed paper")
            print("3. Compare paper with blueprint")
            print("4. Exit")

            choice = input("Choose an option (1-4): ").strip()
            if choice == "1":
                self.handle_register_question()
            elif choice == "2":
                self.handle_assemble_paper()
            elif choice == "3":
                self.handle_compare()
            elif choice == "4":
                print("Exiting Question Paper Blueprint Checker. Goodbye!")
                break
            else:
                print("Invalid choice. Please enter 1, 2, 3, or 4.")


if __name__ == "__main__":
    ValidatedBlueprintApp().run()
