"""Phase 1: Question Paper Blueprint Checker (Procedural Programming).

Uses only functions, loops, conditionals, and built-in Python data structures
(lists, dicts, sets). No custom classes.
"""


def create_initial_data():
    """Return preloaded fictional sample questions and a sample blueprint."""
    blueprint = {
        "name": "CS301 Sample Midterm Blueprint",
        "total_marks": 50,
        "topics": {
            "Databases": 20,
            "Networking": 30,
        },
        "difficulties": {
            "Easy": 15,
            "Medium": 25,
            "Hard": 10,
        },
    }

    questions = [
        {
            "id": "Q1",
            "text": "Define 1NF, 2NF, and 3NF with a short table example.",
            "marks": 5,
            "topic": "Databases",
            "difficulty": "Easy",
        },
        {
            "id": "Q2",
            "text": "Trace B+ tree insertion and page split costs.",
            "marks": 10,
            "topic": "Databases",
            "difficulty": "Hard",
        },
        {
            "id": "Q3",
            "text": "Compare TCP and UDP headers with two use cases each.",
            "marks": 10,
            "topic": "Networking",
            "difficulty": "Easy",
        },
        {
            "id": "Q4",
            "text": "Calculate subnet masks for a /26 CIDR block.",
            "marks": 10,
            "topic": "Networking",
            "difficulty": "Medium",
        },
        {
            "id": "Q5",
            "text": "Explain ARP resolution and switch MAC learning.",
            "marks": 10,
            "topic": "Networking",
            "difficulty": "Medium",
        },
        {
            "id": "Q6",
            "text": "Trace TCP slow start and fast recovery window changes.",
            "marks": 5,
            "topic": "Networking",
            "difficulty": "Medium",
        },
        {
            "id": "Q7",
            "text": "Write an SQL query using window functions to rank scores.",
            "marks": 5,
            "topic": "Databases",
            "difficulty": "Medium",
        },
    ]

    # Default proposed paper has a topic mismatch (Databases 15 vs 20, Networking 35 vs 30)
    proposed_paper_ids = ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]
    return questions, blueprint, proposed_paper_ids


def find_question_by_id(questions, qid):
    """Return the question dict matching qid (case-insensitive), or None."""
    target = qid.strip().upper()
    for q in questions:
        if q["id"].upper() == target:
            return q
    return None


def display_questions(questions):
    """Print all registered questions in a readable table."""
    print("\n--- Registered Question Bank ---")
    for q in questions:
        print(
            f"  {q['id']:<4} | {q['marks']:>2}m | {q['topic']:<12} | {q['difficulty']:<6} | {q['text']}"
        )


def register_question(questions):
    """Core Operation 1: Register a new question in the bank."""
    print("\n=== 1. Register a Question ===")
    next_num = len(questions) + 1
    suggested_id = f"Q{next_num}"
    qid = input(f"Question ID (press Enter for {suggested_id}): ").strip().upper()
    if not qid:
        qid = suggested_id

    if find_question_by_id(questions, qid) is not None:
        print(f"Question ID '{qid}' already exists. Registration cancelled.")
        return

    text = input("Question text: ").strip()
    if not text:
        print("Question text cannot be empty.")
        return

    topic = input("Topic (e.g., Databases, Networking): ").strip()
    if not topic:
        print("Topic cannot be empty.")
        return

    difficulty = input("Difficulty (Easy / Medium / Hard): ").strip().capitalize()
    if difficulty not in ("Easy", "Medium", "Hard"):
        print("Difficulty must be Easy, Medium, or Hard.")
        return

    marks_raw = input("Marks (positive whole number): ").strip()
    if not marks_raw.isdigit() or int(marks_raw) <= 0:
        print("Marks must be a positive whole number.")
        return

    new_question = {
        "id": qid,
        "text": text,
        "marks": int(marks_raw),
        "topic": topic,
        "difficulty": difficulty,
    }
    questions.append(new_question)
    print(f"Registered {qid}: {new_question['marks']}m, {topic}, {difficulty}.")


def assemble_paper(questions, current_paper_ids):
    """Core Operation 2: Assemble a proposed paper by selecting registered questions."""
    print("\n=== 2. Assemble Proposed Paper ===")
    display_questions(questions)
    print(f"\nCurrent paper selection: {', '.join(current_paper_ids) if current_paper_ids else '(none)'}")
    raw = input("Enter question IDs separated by commas (e.g., Q1, Q2, Q3, Q4, Q5, Q7): ").strip()
    if not raw:
        print("No changes made to the proposed paper.")
        return current_paper_ids

    selected_ids = []
    seen = set()
    for token in raw.split(","):
        qid = token.strip().upper()
        if not qid:
            continue
        q = find_question_by_id(questions, qid)
        if q is None:
            print(f"Warning: '{qid}' is not a registered question and was skipped.")
            continue
        if q["id"] in seen:
            print(f"Warning: duplicate '{q['id']}' was skipped.")
            continue
        seen.add(q["id"])
        selected_ids.append(q["id"])

    if not selected_ids:
        print("No valid questions selected. Keeping previous paper.")
        return current_paper_ids

    total = sum(find_question_by_id(questions, qid)["marks"] for qid in selected_ids)
    print(f"Proposed paper updated ({len(selected_ids)} questions, {total} total marks): {', '.join(selected_ids)}")
    return selected_ids


def format_difference(expected, actual):
    """Return signed difference and status label."""
    diff = actual - expected
    if diff == 0:
        return "0 (Match)"
    if diff < 0:
        return f"{diff} (Short by {-diff})"
    return f"+{diff} (Over by {diff})"


def compare_paper_with_blueprint(questions, paper_ids, blueprint):
    """Core Operation 3: Compare the proposed paper against the blueprint."""
    print("\n=== 3. Blueprint Comparison Report ===")
    print(f"Blueprint: {blueprint['name']}")
    print(f"Selected Questions: {', '.join(paper_ids) if paper_ids else '(none)'}")

    selected_questions = []
    for qid in paper_ids:
        q = find_question_by_id(questions, qid)
        if q is not None:
            selected_questions.append(q)

    actual_total = sum(q["marks"] for q in selected_questions)

    actual_topics = {}
    for topic in blueprint["topics"]:
        actual_topics[topic] = 0
    for q in selected_questions:
        actual_topics[q["topic"]] = actual_topics.get(q["topic"], 0) + q["marks"]

    actual_diffs = {"Easy": 0, "Medium": 0, "Hard": 0}
    for q in selected_questions:
        actual_diffs[q["difficulty"]] = actual_diffs.get(q["difficulty"], 0) + q["marks"]

    print("\nCategory     | Item         | Expected | Actual | Difference")
    print("-" * 66)

    all_match = actual_total == blueprint["total_marks"]
    print(
        f"{'Total':<12} | {'Total Marks':<12} | {blueprint['total_marks']:>8} | {actual_total:>6} | "
        f"{format_difference(blueprint['total_marks'], actual_total)}"
    )

    all_topics = sorted(set(blueprint["topics"].keys()) | set(actual_topics.keys()))
    for topic in all_topics:
        exp = blueprint["topics"].get(topic, 0)
        act = actual_topics.get(topic, 0)
        if act != exp:
            all_match = False
        print(
            f"{'Topic':<12} | {topic:<12} | {exp:>8} | {act:>6} | {format_difference(exp, act)}"
        )

    for diff_name in ("Easy", "Medium", "Hard"):
        exp = blueprint["difficulties"].get(diff_name, 0)
        act = actual_diffs.get(diff_name, 0)
        if act != exp:
            all_match = False
        print(
            f"{'Difficulty':<12} | {diff_name:<12} | {exp:>8} | {act:>6} | {format_difference(exp, act)}"
        )

    print("-" * 66)
    if all_match:
        print("Result: Paper MATCHES the blueprint!")
    else:
        print("Result: Paper has DIFFERENCES from the blueprint.")


def main():
    """Run the interactive terminal menu for Phase 1."""
    questions, blueprint, proposed_paper_ids = create_initial_data()

    while True:
        print("\n========================================")
        print(" Question Paper Blueprint Checker (P1)")
        print("========================================")
        print("1. Register a question")
        print("2. Assemble proposed paper")
        print("3. Compare paper with blueprint")
        print("4. Exit")

        choice = input("Choose an option (1-4): ").strip()
        if choice == "1":
            register_question(questions)
        elif choice == "2":
            proposed_paper_ids = assemble_paper(questions, proposed_paper_ids)
        elif choice == "3":
            compare_paper_with_blueprint(questions, proposed_paper_ids, blueprint)
        elif choice == "4":
            print("Exiting Question Paper Blueprint Checker. Goodbye!")
            break
        else:
            print("Invalid choice. Please enter 1, 2, 3, or 4.")


if __name__ == "__main__":
    main()

