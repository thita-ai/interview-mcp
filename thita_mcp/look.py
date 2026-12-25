"""How things look in a chat window. Plain text in fixed width, so it reads the same in every editor."""
import unicodedata

WIDTH = 64


def wide(text):
    """Columns a text takes up. An emoji takes two."""
    return sum(0 if unicodedata.combining(c) or c == "\ufe0f" else 2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def pad(text, width):
    return text + " " * max(0, width - wide(text))


def cut(text, width):
    if wide(text) <= width:
        return text
    out = ""
    for c in text:
        if wide(out + c) > width - 1:
            break
        out += c
    return out.rstrip() + "…"


def bar(part, whole, width=10):
    """Full only when everything passed, and never empty when something did."""
    n = 0 if not whole else round(width * part / whole)
    n = min(n, width - 1) if part < whole else n
    n = max(n, 1) if part else n
    return "█" * n + "░" * (width - n)


def fence(lines):
    return "```text\n" + "\n".join(line.rstrip() for line in lines) + "\n```"


def card(title, lines, right=""):
    """A titled box. The right edge is left open, because fonts disagree about how wide an emoji is."""
    head = f"╭─ {title} " + ("─" * max(1, WIDTH - wide(title) - wide(right) - 6)) + (f" {right}" if right else "")
    return fence([head, "│", *(f"│  {x}" if x else "│" for x in lines), "│", "╰" + "─" * (WIDTH - 1)])


def table(rows, gap=2):
    """Columns lined up. The last one may be any length."""
    widths = [max(wide(str(r[i])) for r in rows) for i in range(len(rows[0]) - 1)] if rows else []
    return ["".join(pad(str(x), w + gap) for x, w in zip(r, widths)) + str(r[-1]) for r in rows]


def wrap(text, width=WIDTH - 4):
    out, line = [], ""
    for word in str(text).split():
        if line and wide(line) + 1 + wide(word) > width:
            out.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return out + [line] if line else out
