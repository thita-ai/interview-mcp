from dataclasses import dataclass


@dataclass(frozen=True)
class Result:
    status: str            # "refunded", "no_refund" or "failed"
    refunded_cents: int = 0
