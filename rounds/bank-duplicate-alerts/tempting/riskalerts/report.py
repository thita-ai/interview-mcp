"""Who got the same alert more than once, from the two exports."""
import csv
import json
from collections import Counter


def impact(deliveries_path, report_path):
    with open(deliveries_path, encoding="utf-8") as f:
        txn = {m["message_id"]: m["txn_id"] for m in (json.loads(line) for line in f if line.strip())}
    with open(report_path, encoding="utf-8", newline="") as f:
        arrived = Counter((r["customer_id"], r["channel"], r["rule"], txn[r["message_id"]]) for r in csv.DictReader(f))
    extra = Counter()
    for key, times in arrived.items():
        extra[key[0]] += times - 1
    customers = {c: n for c, n in extra.items() if n}
    return {"customers": customers, "extra_messages": sum(customers.values())}
