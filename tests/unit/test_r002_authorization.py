"""The role, scope and ownership policy denies incomplete trusted facts."""

from dataclasses import replace

import pytest

from martial_arts_tracker.accounts import Role
from martial_arts_tracker.authorization import (
    Action,
    PermissionRequest,
    Principal,
    ResourceFacts,
    decide,
)

STUDENT_ID = "844702de-3ddd-40f1-b219-ea5cd72ded30"
STUDENT = Principal(STUDENT_ID, Role.STUDENT, 1)
INSTRUCTOR = Principal("eb1075a4-35c0-4dbd-9288-00976463802b", Role.INSTRUCTOR, 1)
FACTS = ResourceFacts(STUDENT_ID, STUDENT_ID, "style-test", True)


@pytest.mark.parametrize(
    ("action", "student", "instructor"),
    [
        (Action.SESSION_VIEW, True, True),
        (Action.SESSION_ACTIVITY, True, True),
        (Action.SESSION_LOGOUT, True, True),
        (Action.CHANGE_CREDENTIAL, True, True),
        (Action.READ_PRACTICE, True, False),
        (Action.WRITE_PRACTICE, True, False),
        (Action.READ_ASSESSMENT, True, True),
        (Action.SUBMIT_GRADE, False, True),
        (Action.CONFIRM_PROMOTION, False, True),
        (Action.MANAGE_CURRICULUM, False, True),
    ],
)
def test_role_matrix(action: Action, student: bool, instructor: bool) -> None:
    request = PermissionRequest(action)
    assert decide(STUDENT, request, FACTS).allowed is student
    assert decide(INSTRUCTOR, request, FACTS).allowed is instructor
    assert not decide(None, request, FACTS).allowed


def test_missing_or_unrelated_scope_denied() -> None:
    request = PermissionRequest(Action.READ_ASSESSMENT)
    assert not decide(
        STUDENT, request, replace(FACTS, recorded_student_id=INSTRUCTOR.account_id)
    ).allowed
    assert not decide(INSTRUCTOR, request, replace(FACTS, instructor_assigned=False)).allowed
    assert not decide(INSTRUCTOR, request, replace(FACTS, style_id=None)).allowed
    assert not decide(replace(STUDENT, account_id="not-an-account"), request, FACTS).allowed


def test_blank_style_fact_never_authorizes_instructor() -> None:
    assert not decide(
        INSTRUCTOR, PermissionRequest(Action.CONFIRM_PROMOTION), replace(FACTS, style_id=" \t")
    ).allowed
