"""Small helpers for the free text people send us."""
import re
import string

BLANK_LINES = re.compile(r"\n{3,}")


def tidy(value):
    """Trim the ends, use plain newlines and allow at most one empty line in a row."""
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    return BLANK_LINES.sub("\n\n", value).strip()


def words(value):
    """The words in a piece of text, ready to compare."""
    stripped = (part.strip(string.punctuation) for part in re.sub(r"[.,!?;:]", " ", value.casefold()).split())
    return [word for word in stripped if word]
