A full refund for a Dasher who is a little late costs too much. Support also wants to cancel orders that are very late and
still not delivered. Add these steps, keeping the ones you have:

| Step | Does | Outcomes |
|---|---|---|
| `LATENESS` | sorts by minutes after the promised minute | `on_time` (under 10), `slightly` (10 to 29), `very` (30 or more) |
| `PARTIAL_REFUND` | refunds up to 30% of the refundable amount, rounded down to a whole cent | one way out |
| `IS_DELIVERED` | reads `order.delivered` | `yes`, `no` |
| `CANCEL_ORDER` | calls `orders.cancel` | one way out |

The money rules in the README still apply. A customer can open another ticket later, when the order has become later
still: each run uses the ETA at that time, and pays whatever is still owed for it.
