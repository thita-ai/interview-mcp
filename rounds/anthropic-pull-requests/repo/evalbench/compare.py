"""What got worse between two runs of the same dataset."""


def regressions(old, new):
    if len(old.results) != len(new.results):
        raise ValueError("the runs have a different number of cases")
    return [after.case_id for before, after in zip(old.results, new.results)
            if before.status == "passed" and after.status in ("failed", "error")]
