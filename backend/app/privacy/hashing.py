from __future__ import annotations

import hashlib
import warnings


DEV_HASH_SALT = "dev-only-change-me"


def hash_irreversible(value: str | None, salt: str | None = None) -> str:
    effective_salt = salt or DEV_HASH_SALT
    if effective_salt == DEV_HASH_SALT:
        warnings.warn("Using development hash salt. Set HASH_SALT in production.", RuntimeWarning, stacklevel=2)
    normalized = "" if value is None else str(value)
    return hashlib.sha256(f"{effective_salt}:{normalized}".encode("utf-8")).hexdigest()
