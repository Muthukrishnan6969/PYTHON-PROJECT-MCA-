"""Phase 2: Question Paper Blueprint Checker (Object-Oriented Programming).

Refactors Phase 1 into classes with clear responsibilities and composition
(QuestionPaper contains Question objects). Keeps the terminal menu and three
core operations independently runnable.
"""

from __future__ import annotations

DIFFICULTIES = ("Easy", "Medium", "Hard")


class Question:
    """Represents a single assessment question."""

    def __init__(self, qid: str, text: str, marks: float, topic: str, difficulty: str):
        self.id = qid.strip().upper()
        self.text = text.strip()
        self.marks = marks
        self.topic = topic.strip()
        self.difficulty = difficulty.strip().capitalize()

    def __repr__(self) -> str:
        return f"Question({self.id!r}, {self.marks}, {self.topic!r}, {self.difficulty!r})"


class Blueprint:
    """Defines target marks for total, topics, and difficulty levels."""

    def __init__(
        self,
        name: str,
        total_marks: float,
        topic_targets: dict[str, float],
        difficulty_targets: dict[str, float],
    ):
        self.name = name
        self.total_marks = total_marks
        self.topic_targets = dict(topic_targets)
        self.difficulty_targets = dict(difficulty_targets)


class QuestionBank:
    """Stores and manages registered Question objects."""

    def __init__(self):
        self._questions: list[Question] = []

    def add_question(self, question: Question) -> bool:
        if self.find_by_id(question.id) is not None:
            return False
        self._questions.append(question)
        return True

    def find_by_id(self, qid: str) -> Question | None:
        target = qid.strip().upper()
        for q in self._questions:
            if q.id == target:
                return q
        return None

    def all_questions(self) -> list[Question]:
        return list(self._questions)

    def next_suggested_id(self) -> str:
        return f"Q{len(self._questions) + 1}"


class QuestionPaper:
    """Represents a proposed question paper composed of Question objects."""

    def __init__(self, questions: list[Question] | None = None):
        self.questions: list[Question] = list(questions) if questions else []

    def replace_questions(self, questions: list[Question]) -> None:
        self.questions = list(questions)

    def question_ids(self) -> list[str]:
        return [q.id for q in self.questions]

    def total_marks(self) -> float:
        return sum(q.marks for q in self.questions)


class BlueprintChecker:
    """Compares a QuestionPaper against a Blueprint."""

    @staticmethod
    def format_difference(expected: float, actual: float) -> str:
        diff = actual - expected
        if diff == 0:
            return "0 (Match)"
        if diff < 0:
            return f"{diff:g} (Short by {-diff:g})"
        return f"+{diff:g} (Over by {diff:g})"

    def compare(self, paper: QuestionPaper, blueprint: Blueprint) -> dict:
        actual_total = paper.total_marks()

        topic_actual: dict[str, float] = {t: 0 for t in blueprint.topic_targets}
        for q in paper.questions:
            topic_actual[q.topic] = topic_actual.get(q.topic, 0) + q.marks

        diff_actual: dict[str, float] = {d: 0 for d in DIFFICULTIES}
        for q in paper.questions:
            diff_actual[q.difficulty] = diff_actual.get(q.difficulty, 0) + q.marks

        rows = [
            {
                "category": "Total",
                "item": "Total Marks",
                "expected": blueprint.total_marks,
                "actual": actual_total,
                "difference": self.format_difference(blueprint.total_marks, actual_total),
                "is_match": actual_total == blueprint.total_marks,
            }
        ]

        for topic in sorted(set(blueprint.topic_targets.keys()) | set(topic_actual.keys())):
            exp = blueprint.topic_targets.get(topic, 0)
            act = topic_actual.get(topic, 0)
            rows.append(
                {
                    "category": "Topic",
                    "item": topic,
                    "expected": exp,
                    "actual": act,
                    "difference": self.format_difference(exp, act),
                    "is_match": act == exp,
                }
            )

        for diff_name in DIFFICULTIES:
            exp = blueprint.difficulty_targets.get(diff_name, 0)
            act = diff_actual.get(diff_name, 0)
            rows.append(
                {
                    "category": "Difficulty",
                    "item": diff_name,
                    "expected": exp,
                    "actual": act,
                    "difference": self.format_difference(exp, act),
                    "is_match": act == exp,
                }
            )

        all_match = all(r["is_match"] for r in rows)
        return {"rows": rows, "all_match": all_match}


def create_sample_environment() -> tuple[QuestionBank, Blueprint, QuestionPaper]:
    """Build preloaded fictional CS301 data using OOP classes."""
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
        bank.add_question(q)

    default_questions = [bank.find_by_id(qid) for qid in ("Q1", "Q2", "Q3", "Q4", "Q5", "Q6")]
    paper = QuestionPaper([q for q in default_questions if q is not None])
    return bank, blueprint, paper


class BlueprintCheckerApp:
    """Terminal menu controller for Phase 2."""

    def __init__(self):
        self.bank, self.blueprint, self.paper = create_sample_environment()
        self.checker = BlueprintChecker()

    def display_questions(self) -> None:
        print("\n--- Registered Question Bank ---")
        for q in self.bank.all_questions():
            print(
                f"  {q.id:<4} | {q.marks:>4g}m | {q.topic:<12} | {q.difficulty:<6} | {q.text}"
            )

    def handle_register_question(self) -> None:
        print("\n=== 1. Register a Question ===")
        suggested = self.bank.next_suggested_id()
        qid = input(f"Question ID (press Enter for {suggested}): ").strip().upper() or suggested
        if self.bank.find_by_id(qid) is not None:
            print(f"Question ID '{qid}' already exists.")
            return

        text = input("Question text: ").strip()
        topic = input("Topic: ").strip()
        difficulty = input("Difficulty (Easy / Medium / Hard): ").strip().capitalize()
        marks_raw = input("Marks (positive whole number): ").strip()

        if not text or not topic or difficulty not in DIFFICULTIES:
            print("Invalid text, topic, or difficulty.")
            return
        if not marks_raw.isdigit() or int(marks_raw) <= 0:
            print("Marks must be a positive whole number.")
            return

        q = Question(qid, text, int(marks_raw), topic, difficulty)
        self.bank.add_question(q)
        print(f"Registered {q.id}: {q.marks:g}m, {q.topic}, {q.difficulty}.")

    def handle_assemble_paper(self) -> None:
        print("\n=== 2. Assemble Proposed Paper ===")
        self.display_questions()
        print(f"\nCurrent paper selection: {', '.join(self.paper.question_ids())}")
        raw = input("Enter question IDs separated by commas (e.g., Q1, Q2, Q3, Q4, Q5, Q7): ").strip()
        if not raw:
            print("No changes made.")
            return

        chosen: list[Question] = []
        seen: set[str] = set()
        for token in raw.split(","):
            qid = token.strip().upper()
            if not qid:
                continue
            q = self.bank.find_by_id(qid)
            if q is None:
                print(f"Warning: '{qid}' not found, skipped.")
                continue
            if q.id in seen:
                print(f"Warning: duplicate '{q.id}' skipped.")
                continue
            seen.add(q.id)
            chosen.append(q)

        if not chosen:
            print("No valid questions selected. Keeping previous paper.")
            return

        self.paper.replace_questions(chosen)
        print(
            f"Proposed paper updated ({len(chosen)} questions, {self.paper.total_marks():g} marks): "
            f"{', '.join(self.paper.question_ids())}"
        )

    def handle_compare(self) -> None:
        print("\n=== 3. Blueprint Comparison Report ===")
        print(f"Blueprint: {self.blueprint.name}")
        print(f"Selected Questions: {', '.join(self.paper.question_ids())}")
        report = self.checker.compare(self.paper, self.blueprint)

        print("\nCategory     | Item         | Expected | Actual | Difference")
        print("-" * 66)
        for row in report["rows"]:
            print(
                f"{row['category']:<12} | {row['item']:<12} | "
                f"{row['expected']:>8g} | {row['actual']:>6g} | {row['difference']}"
            )
        print("-" * 66)
        if report["all_match"]:
            print("Result: Paper MATCHES the blueprint!")
        else:
            print("Result: Paper has DIFFERENCES from the blueprint.")

    def run(self) -> None:
        while True:
            print("\n========================================")
            print(" Question Paper Blueprint Checker (P2)")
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
    BlueprintCheckerApp().run()
