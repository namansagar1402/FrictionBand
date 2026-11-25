"""Small input checks shared by the cost engine and the bounds module."""

from __future__ import annotations

import math


def _is_real(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def require_positive(name: str, value: object) -> None:
    """Raise ValueError unless ``value`` is a finite number greater than zero."""
    if not _is_real(value) or value <= 0:  # type: ignore[operator]
        raise ValueError(f"{name} must be a finite number greater than zero, got {value!r}")


def require_non_negative(name: str, value: object) -> None:
    """Raise ValueError unless ``value`` is a finite number that is zero or more."""
    if not _is_real(value) or value < 0:  # type: ignore[operator]
        raise ValueError(f"{name} must be a finite number that is zero or more, got {value!r}")


def require_positive_int(name: str, value: object) -> None:
    """Raise ValueError unless ``value`` is an integer greater than zero."""
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"{name} must be an integer greater than zero, got {value!r}")


def require_member(name: str, value: object, enum_type: type) -> None:
    """Raise ValueError unless ``value`` is a member of ``enum_type``."""
    if not isinstance(value, enum_type):
        raise ValueError(f"{name} must be a {enum_type.__name__} member, got {value!r}")
