"""Phase 1: Question Paper Blueprint Checker (Procedural Programming).

Uses only functions, loops, conditionals, lists, and dictionaries (no classes).
Preloads fictional sample questions on Python and SQL and a 50-mark blueprint.
"""

VALID_DIFFICULTIES = ("Easy", "Medium", "Hard")


def load_sample_data():
    """Return sample question_bank (list of dicts), blueprint (dict), and paper (list of IDs)."""
    question_bank = [
        {
            "id": "Q1",
            "text": "Explain Python list vs tuple with examples.",
            "marks": 10,
            "topic": "Python",
            "difficulty": "Easy",
        },
        {
            "id": "Q2",
            "text": "Write a Python function using recursion to compute factorial.",
            "marks": 10,
            "topic": "Python",
            "difficulty": "Medium",
        },
        {
            "id": "Q3",
            "text": "Implement a Python decorator to time function execution.",
            "marks": 10,
            "topic": "Python",
            "difficulty": "Hard",
        },
        {
            "id": "Q4",
            "text": "List four SQL aggregate functions with syntax.",
            "marks": 10,
            "topic": "SQL",
            "difficulty": "Easy",
        },
        {
            "id": "Q5",
            "text": "Write an SQL JOIN query across Students and Enrollments.",
            "marks": 10,
            "topic": "SQL",
            "difficulty": "Medium",
        },
        {
            "id": "Q6",
            "text": "Write a Python script to read and count words in a CSV file.",
            "marks": 10,
            "topic": "Python",
            "difficulty": "Medium",
        },
        {
            "id": "Q7",
            "text": "Compare PRIMARY KEY and UNIQUE constraints in SQL.",
            "marks": 5,
            "topic": "SQL",
            "difficulty": "Easy",
        },
        {
            "id": "Q8",
            "text": "Optimize a slow SQL subquery using indexing and CTEs.",
            "marks": 5,
            "topic": "SQL",
            "difficulty": "Hard",
        },
    ]

    blueprint = {
        "total": 50,
        "topics": {"Python": 30, "SQL": 20},
        "difficulties": {"Easy": 20, "Medium": 20, "Hard": 10},
    }

    # Default sample paper passes (Q1-Q5 = 50 marks, Python 30, SQL 20, Easy 20, Med 20, Hard 10)
    paper = ["Q1", "Q2", "Q3", "Q4", "Q5"]
    return question_bank, blueprint, paper


def find_question(question_bank, qid):
    """Return the question dict matching qid, or None if not found."""
    target = qid.strip().upper()
    for q in question_bank:
        if q["id"].upper() == target:
            return q
    return None


def add_question(question_bank):
    """Register a new question after basic procedural checks."""
    print("\n--- Register Question ---")
    qid = input("Question ID (e.g. Q9): ").strip().upper()
    if not qid:
        print("Error: Question ID cannot be empty.")
        return
    if find_question(question_bank, qid) is not None:
        print(f"Error: Duplicate question ID '{qid}'.")
        return

    text = input("Question text: ").strip()
    if not text:
        print("Error: Question text cannot be empty.")
        return

    topic = input("Topic (e.g. Python, SQL): ").strip()
    if not topic:
        print("Error: Topic cannot be empty.")
        return

    difficulty = input("Difficulty (Easy / Medium / Hard): ").strip().capitalize()
    if difficulty not in VALID_DIFFICULTIES:
        print("Error: Difficulty must be Easy, Medium, or Hard.")
        return

    marks_raw = input("Marks (positive whole number): ").strip()
    if not marks_raw.isdigit() or int(marks_raw) <= 0:
        print("Error: Marks must be greater than 0.")
        return

    question_bank.append(
        {
            "id": qid,
            "text": text,
            "marks": int(marks_raw),
            "topic": topic,
            "difficulty": difficulty,
        }
    )
    print(f"Registered question {qid} successfully.")


def view_questions(question_bank):
    """Print all questions in the question bank."""
    print("\n--- Question Bank ---")
    if not question_bank:
        print("No questions registered.")
        return
    for q in question_bank:
        print(
            f"  {q['id']:<4} | {q['marks']:>2}m | {q['topic']:<8} | {q['difficulty']:<6} | {q['text']}"
        )


def set_blueprint(blueprint):
    """Update total, topic, and difficulty targets in the blueprint dict."""
    print("\n--- Set Blueprint ---")
    total_raw = input(f"Total marks (current {blueprint['total']}): ").strip()
    if not total_raw.isdigit() or int(total_raw) <= 0:
        print("Error: Total marks must be a positive whole number.")
        return
    total = int(total_raw)

    topics = {}
    topics_raw = input("Topics (comma-separated, e.g. Python, SQL): ").strip()
    for t in [x.strip() for x in topics_raw.split(",") if x.strip()]:
        val_raw = input(f"  Target marks for topic '{t}': ").strip()
        if not val_raw.isdigit():
            print("Error: Topic target must be a non-negative whole number.")
            return
        topics[t] = int(val_raw)

    difficulties = {}
    for diff in VALID_DIFFICULTIES:
        val_raw = input(f"  Target marks for {diff}: ").strip()
        if not val_raw.isdigit():
            print("Error: Difficulty target must be a non-negative whole number.")
            return
        difficulties[diff] = int(val_raw)

    blueprint["total"] = total
    blueprint["topics"] = topics
    blueprint["difficulties"] = difficulties
    print("Blueprint updated.")


def add_to_paper(question_bank, paper):
    """Add a registered question ID to the paper list."""
    print("\n--- Add Question to Paper ---")
    qid = input("Enter Question ID to add: ").strip().upper()
    q = find_question(question_bank, qid)
    if q is None:
        print(f"Error: Question '{qid}' not found in bank.")
        return
    if q["id"] in paper:
        print(f"Error: Question '{q['id']}' is already in the paper.")
        return
    paper.append(q["id"])
    print(f"Added {q['id']} to paper.")


def remove_from_paper(paper):
    """Remove a question ID from the paper list."""
    print("\n--- Remove Question from Paper ---")
    qid = input("Enter Question ID to remove: ").strip().upper()
    if qid not in paper:
        print(f"Error: Question '{qid}' is not in the paper.")
        return
    paper.remove(qid)
    print(f"Removed {qid} from paper.")


def view_paper(question_bank, paper):
    """Display the currently selected questions and total marks."""
    print("\n--- Current Paper ---")
    if not paper:
        print("Paper is currently empty.")
        return
    total = 0
    for qid in paper:
        q = find_question(question_bank, qid)
        if q is not None:
            total += q["marks"]
            print(f"  {q['id']:<4} | {q['marks']:>2}m | {q['topic']:<8} | {q['difficulty']:<6} | {q['text']}")
    print(f"Total Questions: {len(paper)} | Total Marks: {total}")


def calculate_totals(question_bank, paper):
    """Compute actual total, topic totals, and difficulty totals for the paper."""
    total_marks = 0
    topic_totals = {}
    difficulty_totals = {"Easy": 0, "Medium": 0, "Hard": 0}

    for qid in paper:
        q = find_question(question_bank, qid)
        if q is None:
            continue
        total_marks += q["marks"]
        topic_totals[q["topic"]] = topic_totals.get(q["topic"], 0) + q["marks"]
        difficulty_totals[q["difficulty"]] = (
            difficulty_totals.get(q["difficulty"], 0) + q["marks"]
        )

    return total_marks, topic_totals, difficulty_totals


def check_paper(question_bank, blueprint, paper):
    """Compare paper totals with blueprint and print PASS or FAIL with mismatches."""
    print("\n--- Blueprint Check Result ---")
    actual_total, topic_totals, difficulty_totals = calculate_totals(question_bank, paper)
    mismatches = []

    print(f"{'Category':<12} | {'Item':<10} | {'Expected':>8} | {'Actual':>6} | Status")
    print("-" * 58)

    # 1. Total marks
    exp_total = blueprint["total"]
    status = "Match" if actual_total == exp_total else "Mismatch"
    print(f"{'Total':<12} | {'Total':<10} | {exp_total:>8} | {actual_total:>6} | {status}")
    if actual_total != exp_total:
        mismatches.append(f"Total marks: expected {exp_total}, found {actual_total}")

    # 2. Topic marks
    all_topics = sorted(set(blueprint["topics"].keys()) | set(topic_totals.keys()))
    for topic in all_topics:
        exp = blueprint["topics"].get(topic, 0)
        act = topic_totals.get(topic, 0)
        t_status = "Match" if act == exp else "Mismatch"
        print(f"{'Topic':<12} | {topic:<10} | {exp:>8} | {act:>6} | {t_status}")
        if act != exp:
            mismatches.append(f"Topic {topic}: expected {exp}, found {act}")

    # 3. Difficulty marks
    for diff in VALID_DIFFICULTIES:
        exp = blueprint["difficulties"].get(diff, 0)
        act = difficulty_totals.get(diff, 0)
        d_status = "Match" if act == exp else "Mismatch"
        print(f"{'Difficulty':<12} | {diff:<10} | {exp:>8} | {act:>6} | {d_status}")
        if act != exp:
            mismatches.append(f"Difficulty {diff}: expected {exp}, found {act}")

    print("-" * 58)
    if not mismatches:
        print("OVERALL RESULT: PASS (Paper meets the blueprint)")
    else:
        print("OVERALL RESULT: FAIL")
        for m in mismatches:
            print(f"  - {m}")


def show_menu():
    """Print the Phase 1 menu options."""
    print("\n=== Question Paper Blueprint Checker (Phase 1: Procedural) ===")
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
    """Main procedural menu loop."""
    question_bank, blueprint, paper = load_sample_data()

    while True:
        show_menu()
        choice = input("Choose an option (1-9): ").strip()

        if choice == "1":
            add_question(question_bank)
        elif choice == "2":
            view_questions(question_bank)
        elif choice == "3":
            set_blueprint(blueprint)
        elif choice == "4":
            add_to_paper(question_bank, paper)
        elif choice == "5":
            remove_from_paper(paper)
        elif choice == "6":
            view_paper(question_bank, paper)
        elif choice == "7":
            check_paper(question_bank, blueprint, paper)
        elif choice == "8":
            question_bank, blueprint, paper = load_sample_data()
            print("Sample data reloaded (8 questions, 50-mark blueprint, passing paper Q1-Q5).")
        elif choice == "9":
            print("Goodbye!")
            break
        else:
            print("Invalid option. Please enter 1-9.")


if __name__ == "__main__":
    main()
