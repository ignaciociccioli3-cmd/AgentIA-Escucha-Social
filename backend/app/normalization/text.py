import re
import unicodedata


WHITESPACE_RE = re.compile(r"\s+")


def clean_text(value: str) -> str:
    text = value.replace("\u200b", " ").replace("\xa0", " ")
    text = WHITESPACE_RE.sub(" ", text)
    return text.strip()


def normalize_for_matching(value: str) -> str:
    text = unicodedata.normalize("NFKD", value.lower())
    text = "".join(char for char in text if not unicodedata.combining(char))
    return clean_text(text)

