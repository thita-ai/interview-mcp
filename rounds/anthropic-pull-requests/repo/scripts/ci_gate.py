"""CI calls this after a run. A run that could not be completed must not pass."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evalbench.store import load_run  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("--min-pass-rate", type=float, default=0.9)
    args = parser.parse_args(argv)
    summary = load_run(args.run)
    if summary.count("error"):
        print(f"{summary.count('error')} cases could not be run")
        return 1
    if summary.pass_rate < args.min_pass_rate:
        print(f"pass rate {summary.pass_rate:.0%} is under {args.min_pass_rate:.0%}")
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
