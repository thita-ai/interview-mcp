"""What people can run in a terminal. With no arguments the program is an MCP server."""
import sys
from pathlib import Path

HELP = """thita-interview-mcp            start the server (your editor does this for you)
thita-interview-mcp list       show every round
thita-interview-mcp check DIR  check a round folder against the round format"""


def run():
    """True if there was something to do besides being a server."""
    args = sys.argv[1:]
    if not args:
        return False
    if args == ["list"]:
        from . import catalog, look
        print("\n".join(look.table([(catalog.TYPES[r["type"]][0], r["company"], r["title"], "🔒" if r["access"] == "paid" else "free") for t in catalog.TYPES for r in catalog.of_type(t)])))
    elif len(args) == 2 and args[0] == "check":
        from . import format
        problems = format.check(Path(args[1]).expanduser().resolve())
        print("\n".join(f"- {p}" for p in problems) or "This round follows the format.")
        sys.exit(bool(problems))
    else:
        print(HELP)
        sys.exit(args[0] not in ("-h", "--help", "help"))
    return True
