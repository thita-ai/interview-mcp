import argparse

from .cache import ResponseCache
from .client import FakeModel
from .compare import regressions
from .config import load_config
from .dataset import load_cases
from .report import to_markdown
from .runner import run_suite
from .store import load_run, save_run


def build_parser():
    parser = argparse.ArgumentParser(prog="evalbench")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run")
    run.add_argument("config")
    run.add_argument("--out")
    run.add_argument("--cache", action="store_true", help="reuse stored answers")
    run.add_argument("--cache-dir", default=".evalcache")
    compare = commands.add_parser("compare")
    compare.add_argument("old")
    compare.add_argument("new")
    return parser


def main(argv=None, client=None):
    args = build_parser().parse_args(argv)
    if args.command == "compare":
        worse = regressions(load_run(args.old), load_run(args.new))
        print("\n".join(worse) or "Nothing got worse.")
        return 1 if worse else 0
    config = load_config(args.config)
    cache = ResponseCache(args.cache_dir) if args.cache else None
    summary = run_suite(config, load_cases(config.dataset), client or FakeModel(), cache=cache)
    print(to_markdown(summary))
    if args.out:
        save_run(summary, args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
