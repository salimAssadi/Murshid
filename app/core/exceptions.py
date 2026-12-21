"""Domain exceptions mapped to HTTP in the API layer."""


class AppError(Exception):
    def __init__(self, message: str, *, code: str = "app_error") -> None:
        self.message = message
        self.code = code
        super().__init__(message)


class ConflictError(AppError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="conflict")


class UnauthorizedError(AppError):
    def __init__(self, message: str = "Invalid credentials") -> None:
        super().__init__(message, code="unauthorized")


class ForbiddenError(AppError):
    def __init__(self, message: str = "Forbidden") -> None:
        super().__init__(message, code="forbidden")


class NotFoundError(AppError):
    def __init__(self, message: str = "Not found") -> None:
        super().__init__(message, code="not_found")


class ValidationAppError(AppError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="validation_error")


class BudgetExceededError(AppError):
    def __init__(self, message: str, *, code: str = "budget_exceeded") -> None:
        super().__init__(message, code=code)
