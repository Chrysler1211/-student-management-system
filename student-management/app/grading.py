"""Pure grading helpers (no database access), so they are trivial to unit test."""

# (minimum score, letter, grade points) - checked from the top down
GRADE_SCALE = [
    (90, "A", 4.0),
    (80, "B", 3.0),
    (70, "C", 2.0),
    (60, "D", 1.0),
    (0, "F", 0.0),
]
PASSING_SCORE = 60


def _lookup(score: float) -> tuple[str, float]:
    for minimum, letter, points in GRADE_SCALE:
        if score >= minimum:
            return letter, points
    return "F", 0.0


def letter_grade(score: float | None) -> str | None:
    return None if score is None else _lookup(score)[0]


def grade_points(score: float | None) -> float | None:
    return None if score is None else _lookup(score)[1]


def compute_gpa(enrollments) -> float | None:
    """Credit-weighted GPA over graded enrollments (retakes each count)."""
    graded = [e for e in enrollments if e.score is not None]
    total_credits = sum(e.course.credits for e in graded)
    if not total_credits:
        return None
    weighted = sum(grade_points(e.score) * e.course.credits for e in graded)
    return round(weighted / total_credits, 2)


def credits_earned(enrollments) -> int:
    return sum(
        e.course.credits
        for e in enrollments
        if e.score is not None and e.score >= PASSING_SCORE
    )
