from types import SimpleNamespace

import pytest

from app.grading import compute_gpa, credits_earned, grade_points, letter_grade


@pytest.mark.parametrize(
    "score, letter, points",
    [
        (100, "A", 4.0),
        (90, "A", 4.0),
        (89.99, "B", 3.0),
        (80, "B", 3.0),
        (70, "C", 2.0),
        (60, "D", 1.0),
        (59.99, "F", 0.0),
        (0, "F", 0.0),
    ],
)
def test_scale_boundaries(score, letter, points):
    assert letter_grade(score) == letter
    assert grade_points(score) == points


def test_ungraded_has_no_grade():
    assert letter_grade(None) is None
    assert grade_points(None) is None


def _enrollment(score, credits):
    return SimpleNamespace(score=score, course=SimpleNamespace(credits=credits))


def test_gpa_is_credit_weighted_and_ignores_ungraded():
    enrollments = [_enrollment(95, 3), _enrollment(75, 4), _enrollment(None, 6)]
    assert compute_gpa(enrollments) == 2.86  # (4.0*3 + 2.0*4) / 7
    assert credits_earned(enrollments) == 7


def test_gpa_none_when_nothing_graded():
    assert compute_gpa([_enrollment(None, 3)]) is None
    assert credits_earned([_enrollment(None, 3)]) == 0


def test_failed_course_earns_no_credits():
    assert credits_earned([_enrollment(40, 3), _enrollment(65, 2)]) == 2
