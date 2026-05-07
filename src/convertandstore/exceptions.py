class ConvertAndStoreError(Exception):
    """Base SDK error."""

    def __init__(self, message: str, status: int | None = None, details: object | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.details = details


class ApiError(ConvertAndStoreError):
    """Raised when the API returns an error response."""


class AuthenticationError(ApiError):
    """Raised when authentication fails or a token is rejected."""


class NetworkError(ConvertAndStoreError):
    """Raised when an HTTP request cannot be completed."""


class ValidationError(ConvertAndStoreError):
    """Raised when local input validation fails before a request is sent."""
