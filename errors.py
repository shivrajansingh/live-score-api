"""Application error types shared by the data source and HTTP layer."""


class ApiError(Exception):
    """Base class for errors that should be returned to API clients."""

    def __init__(self, message, status_code=500, error_type="internal_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_type = error_type


class BadRequestError(ApiError):
    def __init__(self, message="Invalid request."):
        super().__init__(message, status_code=400, error_type="bad_request")


class NotFoundError(ApiError):
    def __init__(self, message="The requested resource was not found."):
        super().__init__(message, status_code=404, error_type="not_found")


class UpstreamError(ApiError):
    """Raised when the configured upstream data source fails or misbehaves."""

    def __init__(self, message="The upstream data source is unavailable."):
        super().__init__(message, status_code=502, error_type="upstream_error")
