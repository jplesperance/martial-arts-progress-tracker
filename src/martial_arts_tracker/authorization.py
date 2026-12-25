"""Trusted authorization facts and deny-by-default permission decisions."""

from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from martial_arts_tracker.accounts import Role


class Action(StrEnum):
    SESSION_VIEW = "session.view"
    SESSION_ACTIVITY = "session.activity"
    SESSION_LOGOUT = "session.logout"
    CHANGE_CREDENTIAL = "account.change_own_password"
    MANAGE_CURRICULUM = "curriculum.manage"
    READ_PRACTICE = "practice.record.read_own"
    WRITE_PRACTICE = "practice.record.write_own"
    READ_ASSESSMENT = "assessment.recording_grade.read"
    SUBMIT_GRADE = "assessment.grade.submit"
    CONFIRM_PROMOTION = "promotion.confirm"


@dataclass(frozen=True, slots=True)
class Principal:
    account_id: str
    role: Role
    auth_revision: int


@dataclass(frozen=True, slots=True)
class PermissionRequest:
    action: Action


@dataclass(frozen=True, slots=True)
class ResourceFacts:
    owner_account_id: str | None = None
    recorded_student_id: str | None = None
    style_id: str | None = None
    instructor_assigned: bool = False


@dataclass(frozen=True, slots=True)
class PermissionDecision:
    allowed: bool


def _identity(value: str) -> bool:
    try:
        parsed = UUID(value)
        return parsed.version == 4 and str(parsed) == value
    except (ValueError, TypeError, AttributeError):
        return False


def decide(
    principal: Principal | None, request: PermissionRequest, resource: ResourceFacts | None = None
) -> PermissionDecision:
    if (
        principal is None
        or not isinstance(principal.role, Role)
        or not _identity(principal.account_id)
        or type(principal.auth_revision) is not int
        or principal.auth_revision < 1
        or not isinstance(request.action, Action)
    ):
        return PermissionDecision(False)
    action = request.action
    if action in {
        Action.SESSION_VIEW,
        Action.SESSION_ACTIVITY,
        Action.SESSION_LOGOUT,
        Action.CHANGE_CREDENTIAL,
    }:
        return PermissionDecision(True)
    if resource is None or not isinstance(resource.style_id, str) or not resource.style_id.strip():
        return PermissionDecision(False)
    if principal.role == Role.STUDENT:
        if action in {Action.READ_PRACTICE, Action.WRITE_PRACTICE}:
            return PermissionDecision(resource.owner_account_id == principal.account_id)
        return PermissionDecision(
            action == Action.READ_ASSESSMENT
            and resource.recorded_student_id == principal.account_id
        )
    return PermissionDecision(
        resource.instructor_assigned is True
        and action
        in {
            Action.MANAGE_CURRICULUM,
            Action.READ_ASSESSMENT,
            Action.SUBMIT_GRADE,
            Action.CONFIRM_PROMOTION,
        }
    )
