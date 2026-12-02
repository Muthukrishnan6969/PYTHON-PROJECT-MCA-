"""Phase 2: Object-oriented domain models for Question Paper Blueprint Checker."""

VALID_DIFFICULTIES = ("Easy", "Medium", "Hard")


class Question:
    """Represents a single question with marks, topic, and difficulty."""

    def __init__(self, qid, text, marks, topic, difficulty):
        self.id = qid.strip().upper()
        self.text = text.strip()
        self.marks = marks
        self.topic = topic.strip()
        self.difficulty = difficulty.strip().capitalize()

    def __repr__(self):
        return f"Question({self.id!r}, {self.marks}, {self.topic!r}, {self.difficulty!r})"


class QuestionBank:
    """Stores and manages registered Question objects."""

    def __init__(self):
        self._questions = []

    def add_question(self, question):
        """Add a Question if its ID is not already registered."""
        if self.find_by_id(question.id) is not None:
            return False
        self._questions.append(question)
        return True

    def find_by_id(self, qid):
        """Return the Question with matching ID, or None."""
        target = qid.strip().upper()
        for q in self._questions:
            if q.id == target:
                return q
        return None

    def list_questions(self):
        """Return a shallow copy of all registered questions."""
        return list(self._questions)


class Blueprint:
    """Defines expected total, topic, and difficulty marks."""

    def __init__(self, total, topics, difficulties):
        self.total = total
        self.topics = dict(topics)
        self.difficulties = dict(difficulties)


class Paper:
    """Represents a proposed paper composed of Question objects."""

    def __init__(self):
        self.questions = []

    def add_question(self, question):
        """Add a Question if it is not already in the paper."""
        for existing in self.questions:
            if existing.id == question.id:
                return False
        self.questions.append(question)
        return True

    def remove_question(self, qid):
        """Remove a Question by ID; return True if removed."""
        target = qid.strip().upper()
        for idx, q in enumerate(self.questions):
            if q.id == target:
                self.questions.pop(idx)
                return True
        return False

    def total_marks(self):
        """Return sum of marks for all questions in the paper."""
        return sum(q.marks for q in self.questions)
