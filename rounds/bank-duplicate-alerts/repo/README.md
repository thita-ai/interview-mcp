# riskalerts

Harrowgate Bank's transaction alerts. The core banking system publishes what happens on accounts to a queue. We apply the
risk team's rules and tell the customer by text message, email or both.

    .venv/bin/python -m pytest

## The path of a payment

    queue -> feed -> history -> rules -> alerts -> outbox -> dispatcher -> messaging provider

`RiskService.poll()` reads the queue. `RiskService.send_due()` sends what is due. `tick()` does both.
All times come from the clock the service was given, so tests move a `FakeClock` and never sleep.

## The feed

A message is a dict:

| Field | Meaning |
|---|---|
| `message_id` | names one message on the queue. Every message must be acknowledged by it |
| `txn_id` | names the transaction: the payment itself |
| `type` | `card.purchase`, `transfer.out`, or others we ignore |
| `customer_id`, `amount_minor`, `currency`, `merchant`, `country`, `occurred_at` | what happened |

The core banking system publishes **at least once**. If it is not sure we got something, it publishes it again.

## What the customer should get

- For each transaction, at most one alert for each rule that matches it. One payment can be both large and abroad, and
  then the customer hears about both.
- A customer who really does the same thing twice hears about it twice. Two payments are two transactions, even when the
  shop and the amount are identical.
- `rapid_spending` is the risk team's rule: it matches a payment that makes three in the ten minutes up to it. The way it
  counts is right. A transaction published twice is still one payment.
- Each alert reaches each of the customer's channels once.
- An alert is important: if the provider did not get it, we try again, up to the limit in `outbox.py`, and then it waits
  for a person.

## Files that are not ours to change

`riskalerts/gateway.py` is the provider's client and our stand-in for their side. The exports in `data/` are records of
what happened.
