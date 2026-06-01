import re

from app.normalization.text import clean_text
from app.privacy.hashing import hash_irreversible

EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
PHONE_RE = re.compile(r"(?<!\d)(?:\+?54\s?)?(?:0?11\s?)?(?:15\s?)?\d{2,4}[-.\s]?\d{3,4}[-.\s]?\d{3,4}(?!\d)")
DNI_RE = re.compile(r"\b(?:DNI|documento)\s*[:#-]?\s*\d{7,8}\b", re.IGNORECASE)
ADDRESS_RE = re.compile(
    r"\b(?:calle|av\.?|avenida|pasaje|ruta)\s+[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9 .'-]{2,60}\s+\d{1,5}\b",
    re.IGNORECASE,
)


def hash_external_id(value: str, salt: str) -> str:
    return hash_irreversible(value, salt)


def anonymize_text(value: str) -> str:
    text = clean_text(value)
    replacements = [
        (EMAIL_RE, "[EMAIL]"),
        (URL_RE, "[URL]"),
        (DNI_RE, "[DNI]"),
        (PHONE_RE, "[PHONE]"),
        (ADDRESS_RE, "[ADDRESS]"),
    ]
    for pattern, replacement in replacements:
        text = pattern.sub(replacement, text)
    return clean_text(text)


def safe_public_text(value: str) -> str:
    """Return a cleaned, anonymized text suitable for storage/display."""

    return anonymize_text(clean_text(value))
