"""Small helpers for the free text people send us."""
import re

BLANK_LINES = re.compile(r"\n{3,}")
WORD = re.compile(r"[^\W_]+")


def tidy(value):
    """Trim the ends, use plain newlines and allow at most one empty line in a row."""
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    return BLANK_LINES.sub("\n\n", value).strip()


def words(value):
    """The runs of letters and digits in a piece of text, case folded."""
    return WORD.findall(value.casefold())
