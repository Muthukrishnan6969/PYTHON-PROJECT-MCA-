"""Phase 3: Terminal menu with try/except error handling so bad input never crashes."""

from checker import Checker
from exceptions import BlueprintCheckerError
from models import Blueprint, Paper, Question, QuestionBank, VALID_DIFFICULTIES


def load_sample_data():
    """Return populated QuestionBank, Blueprint, and passing Paper (Q1-Q5)."""
    bank = QuestionBank()
    samples = [
        Question("Q1", "Explain Python list vs tuple with examples.", 10, "Python", "Easy"),
        Question("Q2", "Write a Python function using recursion to compute factorial.", 10, "Python", "Medium"),
        Question("Q3", "Implement a Python decorator to time function execution.", 10, "Python", "Hard"),
        Question("Q4", "List four SQL aggregate functions with syntax.", 10, "SQL", "Easy"),
        Question("Q5", "Write an SQL JOIN query across Students and Enrollments.", 10, "SQL", "Medium"),
        Question("Q6", "Write a Python script to read and count words in a CSV file.", 10, "Python", "Medium"),
        Question("Q7", "Compare PRIMARY KEY and UNIQUE constraints in SQL.", 5, "SQL", "Easy"),
        Question("Q8", "Optimize a slow SQL subquery using indexing and CTEs.", 5, "SQL", "Hard"),
    ]
    for q in samples:
        bank.add_question(q)

    blueprint = Blueprint(
        total=50,
        topics={"Python": 30, "SQL": 20},
        difficulties={"Easy": 20, "Medium": 20, "Hard": 10},
    )

    paper = Paper()
    for qid in ("Q1", "Q2", "Q3", "Q4", "Q5"):
        paper.add_question(bank.get_question(qid))

    return bank, blueprint, paper


def show_menu():
    print("\n=== Question Paper Blueprint Checker (Phase 3: Error Handling) ===")
    print("1. Register question")
    print("2. View questions")
    print("3. Set blueprint")
    print("4. Add question to paper")
    print("5. Remove question from paper")
    print("6. View paper")
    print("7. Check paper against blueprint")
    print("8. Load sample data")
    print("9. Exit")


def main():
    bank, blueprint, paper = load_sample_data()
    checker = Checker()

    while True:
        show_menu()
        choice = input("Choose an option (1-9): ").strip()

        try:
            if choice == "1":
                qid = input("Question ID (e.g. Q9): ")
                text = input("Question text: ")
                topic = input("Topic (e.g. Python, SQL): ")
                difficulty = input("Difficulty (Easy / Medium / Hard): ")
                marks = input("Marks (positive whole number): ")
                q = Question(qid, text, marks, topic, difficulty)
                bank.add_question(q)
                print(f"Registered question {q.id} successfully.")

            elif choice == "2":
                print("\n--- Question Bank ---")
                for q in bank.list_questions():
                    print(f"  {q.id:<4} | {q.marks:>2}m | {q.topic:<8} | {q.difficulty:<6} | {q.text}")

            elif choice == "3":
                total = input(f"Total marks (current {blueprint.total}): ")
                topics_raw = input("Topics (comma-separated, e.g. Python, SQL): ")
                topics = {}
                for t in [x.strip() for x in topics_raw.split(",") if x.strip()]:
                    topics[t] = input(f"  Target marks for topic '{t}': ")
                diffs = {}
                for diff in VALID_DIFFICULTIES:
                    diffs[diff] = input(f"  Target marks for {diff}: ")
                blueprint = Blueprint(total, topics, diffs)
                print("Blueprint updated.")

            elif choice == "4":
                qid = input("Enter Question ID to add: ")
                q = bank.get_question(qid)
                paper.add_question(q)
                print(f"Added {q.id} to paper.")

            elif choice == "5":
                qid = input("Enter Question ID to remove: ")
                paper.remove_question(qid)
                print(f"Removed {qid.strip().upper()} from paper.")

            elif choice == "6":
                print("\n--- Current Paper ---")
                if not paper.questions:
                    print("Paper is currently empty.")
                else:
                    for q in paper.questions:
                        print(f"  {q.id:<4} | {q.marks:>2}m | {q.topic:<8} | {q.difficulty:<6} | {q.text}")
                    print(f"Total Questions: {len(paper.questions)} | Total Marks: {paper.total_marks()}")

            elif choice == "7":
                result = checker.check(paper, blueprint)
                print("\n--- Blueprint Check Result ---")
                print(f"{'Category':<12} | {'Item':<10} | {'Expected':>8} | {'Actual':>6} | Status")
                print("-" * 58)
                for row in result.rows:
                    print(
                        f"{row['category']:<12} | {row['item']:<10} | "
                        f"{row['expected']:>8} | {row['actual']:>6} | {row['status']}"
                    )
                print("-" * 58)
                print(f"OVERALL RESULT: {result.status_label}")
                for m in result.mismatches:
                    print(f"  - {m}")

            elif choice == "8":
                bank, blueprint, paper = load_sample_data()
                print("Sample data reloaded.")

            elif choice == "9":
                print("Goodbye!")
                break
            else:
                print("Invalid option. Please enter 1-9.")

        except (BlueprintCheckerError, ValueError) as exc:
            print(f"Error: {exc}")


if __name__ == "__main__":
    main()
