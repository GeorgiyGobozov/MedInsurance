"""Domain specific exceptions and their FastAPI handlers.

MASTER.md requires custom exceptions instead of raising bare ``Exception``.
Every error carries a stable ``code`` so the SPA and Postman tests can assert on it,
while ``detail`` keeps the standard FastAPI response shape.
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Base class for all handled application errors.

    Attributes:
        status_code: HTTP status code returned to the client.
        code: Stable machine readable error identifier.
        message: Human readable explanation.
        details: Optional additional payload (for example a conflicting field name).
    """

    status_code: int = status.HTTP_400_BAD_REQUEST
    code: str = "app_error"

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def to_payload(self) -> dict[str, Any]:
        """Build the JSON body for this error."""
        return {"detail": self.message, "code": self.code, "details": self.details}


class EmailAlreadyExistsError(AppError):
    """Raised when a user tries to register an already taken email."""

    status_code = status.HTTP_409_CONFLICT
    code = "email_already_exists"


class InvalidCredentialsError(AppError):
    """Raised when email or password is wrong."""

    status_code = status.HTTP_401_UNAUTHORIZED
    code = "invalid_credentials"


class InvalidTokenError(AppError):
    """Raised when a JWT is malformed, expired or refers to a missing user."""

    status_code = status.HTTP_401_UNAUTHORIZED
    code = "invalid_token"


class PermissionDeniedError(AppError):
    """Raised when the authenticated user has no access to the requested object."""

    status_code = status.HTTP_403_FORBIDDEN
    code = "permission_denied"


class NotFoundError(AppError):
    """Raised when an entity does not exist or was soft deleted."""

    status_code = status.HTTP_404_NOT_FOUND
    code = "not_found"


class ClaimLockedError(AppError):
    """Raised when a claim that is no longer a draft is edited."""

    status_code = status.HTTP_409_CONFLICT
    code = "claim_locked"


class InvalidTransitionError(AppError):
    """Raised when an action is not allowed for the current claim status."""

    status_code = status.HTTP_409_CONFLICT
    code = "invalid_transition"


class FileValidationError(AppError):
    """Raised when an uploaded document is too large or has an unsupported type."""

    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    code = "file_validation_error"


class FileTooLargeError(AppError):
    """Raised when an uploaded document exceeds the configured size limit."""

    status_code = status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
    code = "file_too_large"


class RegistryConflictError(AppError):
    """Raised when a registry cannot be built or its status cannot change."""

    status_code = status.HTTP_409_CONFLICT
    code = "registry_conflict"


class PolicyNotAvailableError(AppError):
    """Raised when a policy cannot be attached to a claim (inactive or expired)."""

    status_code = status.HTTP_409_CONFLICT
    code = "policy_not_available"


class RoleSelectionForbiddenError(AppError):
    """Raised when public role selection is disabled but a role was supplied."""

    status_code = status.HTTP_403_FORBIDDEN
    code = "role_selection_forbidden"


class InvalidPatientError(AppError):
    """Raised when a policy is attached to a user that is not a patient."""

    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    code = "invalid_patient"


class PolicyNumberExistsError(AppError):
    """Raised when a policy number is already registered."""

    status_code = status.HTTP_409_CONFLICT
    code = "policy_number_exists"


class DuplicateEntityError(AppError):
    """Raised when a generic unique constraint is violated."""

    status_code = status.HTTP_409_CONFLICT
    code = "duplicate_entity"


class InvalidPolicyPeriodError(AppError):
    """Raised when a policy end date precedes its start date."""

    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    code = "invalid_policy_period"


def register_exception_handlers(app: FastAPI) -> None:
    """Attach handlers that map :class:`AppError` instances to JSON responses.

    Args:
        app: FastAPI application instance.
    """

    @app.exception_handler(AppError)
    async def _app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        headers = {}
        if exc.status_code == status.HTTP_401_UNAUTHORIZED:
            headers["WWW-Authenticate"] = "Bearer"
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.to_payload(),
            headers=headers,
        )
