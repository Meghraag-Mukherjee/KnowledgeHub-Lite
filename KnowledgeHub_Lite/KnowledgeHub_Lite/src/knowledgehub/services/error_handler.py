from knowledgehub.services.reliability import (
    TransientError,
    PermanentError,
    ValidationError,
    NotFoundError,
    PermissionDeniedError
)


def classify_error(error):

    if isinstance(error, TransientError):
        return "TRANSIENT_ERROR"

    if isinstance(error, ValidationError):
        return "VALIDATION_ERROR"

    if isinstance(error, NotFoundError):
        return "NOT_FOUND"

    if isinstance(error, PermissionDeniedError):
        return "PERMISSION_DENIED"

    if isinstance(error, PermanentError):
        return "PERMANENT_ERROR"

    return "UNKNOWN_ERROR"