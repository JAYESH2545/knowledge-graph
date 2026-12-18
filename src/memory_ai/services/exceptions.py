class ServiceError(Exception):
    """Base error for service-layer business rule failures."""


class NotFoundError(ServiceError):
    """Raised when a requested resource does not exist or is not accessible."""


class ConflictError(ServiceError):
    """Raised when a requested operation violates a uniqueness or state constraint."""
