class JobNotFoundError(LookupError):
    """El trabajo no existe."""


class JobPermissionError(PermissionError):
    """La cuenta no es propietaria del trabajo."""


class IdempotencyConflictError(ValueError):
    """La clave o el trabajo activo entra en conflicto."""


class InvalidJobTransitionError(ValueError):
    """La transición solicitada no es válida."""
