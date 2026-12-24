def to_markdown(summary):
    lines = [
        f"# {summary.name} ({summary.model})",
        "",
        f"Pass rate: {summary.pass_rate:.0%}",
        f"Passed {summary.count('passed')}, failed {summary.count('failed')}, errors {summary.count('error')}, "
        f"skipped {summary.count('skipped')}",
        f"Cost: ${summary.cost_usd:.4f}",
    ]
    bad = [r for r in summary.results if r.status in ("failed", "error")]
    if bad:
        lines += ["", "## Not passing", ""]
        lines += [f"- {r.case_id}: {r.status} {r.detail}".rstrip() for r in bad]
    return "\n".join(lines) + "\n"
