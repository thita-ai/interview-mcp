# Late order refunds

Customers open a ticket that says "my order was late". This service runs a small workflow that checks the order and pays
a refund without a support agent. This file is the contract. The current task brief adds to it.

## Run the tests

    .venv/bin/python -m pytest

The tests use the fake services in `tests/fakes.py`. Scoring uses its own copy of `tests/`, so changes there don't count.

## The entry point

    from refunds import handle_late_order

    result = handle_late_order(order_id, services, workflow)

- `services` is a `refunds.services.Services`: the order, payment and notification clients.
- `workflow` is the text of a workflow (below). Every call says which workflow to run.
- It returns a `refunds.results.Result`:
  - `status` is `"refunded"` if this run paid money, `"no_refund"` if it finished without paying, and `"failed"` if a lookup,
    cancel or refund it needed could not be completed. It returns `"failed"` and does not raise.
  - `refunded_cents` is the money this run paid.

If you keep anything in memory between runs, keep it per `services` object: two different `services` objects never share
orders, even when the order ids look the same.

Callers and tests use only this function and these two types. Everything else in `refunds/` is yours to change.

## Workflows

A workflow is a graph, one edge per line. Blank lines and lines starting with `#` are ignored.

    START -> IS_LATE
    IS_LATE:yes -> FULL_REFUND
    IS_LATE:no -> END
    FULL_REFUND -> END

A run starts at `START`. Each step produces one outcome and follows only the edge for that outcome, until it reaches
`END`. Steps with one way out have no `:outcome`. The order of the lines means nothing. You can assume workflows are
well formed.

| Step | Does | Outcomes |
|---|---|---|
| `START`, `END` | nothing | one way out, or none |
| `IS_LATE` | compares the ETA with the promised time | `yes`, `no` |
| `FULL_REFUND` | refunds the customer up to the full amount | one way out |

## Time

`order.promised_minute` and `orders.get_eta(order_id)` are whole minutes on the same clock. For a delivered order the ETA
is the minute it arrived. An order is late when the ETA is **10 minutes or more** after the promised minute.

## Money

- All money is in whole cents.
- The refundable amount of an order is `subtotal_cents + fees_cents`. The tip belongs to the Dasher and is never refunded.
- `order.refunded_cents` is what has already been refunded, by anyone, for any reason.
- A refund step tops the customer **up to** its level. It pays the level minus what has already been refunded (including
  by an earlier step of the same run), and pays nothing if that is zero or less.

## Messages

Each time money is refunded, the customer gets one message about it. No refund, no message. The wording is up to you.

## The other services

The interfaces are in `refunds/services.py`. Any call can raise:

- `Unavailable`: the service did nothing.
- `NoReply`: the request may or may not have happened. You can't tell which.

`payments.refund(order_id, amount_cents, key)` pays money. The payment service remembers `key`: the same key with the same
order and amount returns the first refund again and pays nothing more. The same key with a different amount raises
`KeyConflict`. A refund of zero or less, or one that would take the total past the refundable amount, raises `Rejected`.

`notifications.send(customer_id, message, key)` also remembers `key` and ignores a repeat.

`orders.cancel(order_id)` is safe to call more than once.
