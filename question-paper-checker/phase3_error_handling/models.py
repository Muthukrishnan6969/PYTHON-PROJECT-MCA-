"""Phase 3: Validated OOP models with custom exception handling."""

from exceptions import (
    DuplicateQuestionError,
    InvalidBlueprintError,
    InvalidDifficultyError,
    InvalidMarksError,
    QuestionNotFoundError,
)

VALID_DIFFICULTIES = ("Easy", "Medium", "Hard")


def parse_positive_int(raw_value, field_name="Marks"):
    """Parse raw_value as a strictly positive integer (> 0)."""
    if isinstance(raw_value, bool):
        raise InvalidMarksError(f"{field_name} must be a positive whole number.")
    try:
        value = int(raw_value)
    except (TypeError, ValueError) as exc:
        raise InvalidMarksError(f"{field_name} must be a whole number.") from exc
    if value <= 0:
        raise InvalidMarksError(f"{field_name} must be greater than 0.")
    return value


def parse_non_negative_int(raw_value, field_name="Target"):
    """Parse raw_value as a non-negative integer (>= 0)."""
    if isinstance(raw_value, bool):
        raise InvalidBlueprintError(f"{field_name} must be a non-negative whole number.")
    try:
        value = int(raw_value)
    except (TypeError, ValueError) as exc:
        raise InvalidBlueprintError(f"{field_name} must be a whole number.") from exc
    if value < 0:
        raise InvalidBlueprintError(f"{field_name} cannot be negative.")
    return value


class Question:
    """Validated question with ID, text, positive marks, topic, and difficulty."""

    def __init__(self, qid, text, marks, topic, difficulty):
        if not isinstance(qid, str) or not qid.strip():
            raise QuestionNotFoundError("Question ID cannot be empty.")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Question text cannot be empty.")
        if not isinstance(topic, str) or not topic.strip():
            raise ValueError("Topic cannot be empty.")

        norm_diff = str(difficulty).strip().capitalize()
        if norm_diff not in VALID_DIFFICULTIES:
            raise InvalidDifficultyError(
                f"Invalid difficulty '{difficulty}'. Choose Easy, Medium, or Hard."
            )

        self.id = qid.strip().upper()
        self.text = text.strip()
        self.marks = parse_positive_int(marks, "Marks")
        self.topic = topic.strip()
        self.difficulty = norm_diff

    def __repr__(self):
        return f"Question({self.id!r}, {self.marks}, {self.topic!r}, {self.difficulty!r})"


class QuestionBank:
    """Stores unique Question objects and raises clear errors on duplicates/missing IDs."""

    def __init__(self):
        self._questions = {}

    def add_question(self, question):
        if question.id in self._questions:
            raise DuplicateQuestionError(
                f"Question ID '{question.id}' is already registered."
            )
        self._questions[question.id] = question

    def get_question(self, qid):
        if not isinstance(qid, str) or not qid.strip():
            raise QuestionNotFoundError("Question ID cannot be empty.")
        target = qid.strip().upper()
        if target not in self._questions:
            raise QuestionNotFoundError(f"Question '{target}' was not found in the bank.")
        return self._questions[target]

    def list_questions(self):
        return list(self._questions.values())


class Blueprint:
    """Validated assessment blueprint enforcing consistent topic and difficulty sums."""

    def __init__(self, total, topics, difficulties):
        try:
            self.total = parse_positive_int(total, "Blueprint total")
        except InvalidMarksError as exc:
            raise InvalidBlueprintError(str(exc)) from exc

        if not topics:
            raise InvalidBlueprintError("Blueprint must include at least one topic target.")

        clean_topics = {}
        for topic_name, target in topics.items():
            clean_name = str(topic_name).strip()
            if not clean_name:
                raise InvalidBlueprintError("Topic name in blueprint cannot be empty.")
            clean_topics[clean_name] = parse_non_negative_int(target, f"Topic '{clean_name}'")

        clean_diffs = {}
        for diff in VALID_DIFFICULTIES:
            clean_diffs[diff] = parse_non_negative_int(
                difficulties.get(diff, 0), f"Difficulty '{diff}'"
            )

        if sum(clean_topics.values()) != self.total:
            raise InvalidBlueprintError(
                f"Topic targets sum to {sum(clean_topics.values())}, which must equal total ({self.total})."
            )
        if sum(clean_diffs.values()) != self.total:
            raise InvalidBlueprintError(
                f"Difficulty targets sum to {sum(clean_diffs.values())}, which must equal total ({self.total})."
            )

        self.topics = clean_topics
        self.difficulties = clean_diffs


class Paper:
    """Proposed paper composed of unique Question objects."""

    def __init__(self):
        self.questions = []

    def add_question(self, question):
        if any(q.id == question.id for q in self.questions):
            raise DuplicateQuestionError(
                f"Question '{question.id}' is already in the paper."
            )
        self.questions.append(question)

    def remove_question(self, qid):
        target = str(qid).strip().upper()
        for idx, q in enumerate(self.questions):
            if q.id == target:
                self.questions.pop(idx)
                return
        raise QuestionNotFoundError(f"Question '{target}' is not in the paper.")

    def total_marks(self):
        return sum(q.marks for q in self.questions)
