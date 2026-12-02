"""Phase 4 (reused from Phase 3): Custom exceptions for Question Paper Blueprint Checker."""


class BlueprintCheckerError(Exception):
    """Base exception for all Blueprint Checker errors."""


class DuplicateQuestionError(BlueprintCheckerError):
    """Raised when adding a question ID that already exists."""


class QuestionNotFoundError(BlueprintCheckerError):
    """Raised when referencing a question ID that does not exist."""


class InvalidMarksError(BlueprintCheckerError):
    """Raised when question marks are non-numeric, zero, or negative."""


class InvalidDifficultyError(BlueprintCheckerError):
    """Raised when difficulty is not Easy, Medium, or Hard."""


class InvalidBlueprintError(BlueprintCheckerError):
    """Raised when blueprint targets are negative or do not sum to total."""


class EmptyPaperError(BlueprintCheckerError):
    """Raised when checking a paper that has no questions."""
