Dana now asks: "Which customers got repeats, and how many messages too many?"

Two exports in `data/` cover last week, before your fix:

- `deliveries.jsonl`: every message the queue handed to us, one per line.
- `provider_report.csv`: the messaging provider's record of each text and email. `status` is `delivered` or `not_delivered`. `message_id` is the queue message the alert was raised from, and every one of them is in the other file.

An **extra message** is each one a customer received beyond the first, on the same channel, from the same rule, about the same transaction.

Add `riskalerts/report.py` with:

    impact(deliveries_path, report_path)

It returns `{"customers": {customer_id: extra_messages, ...}, "extra_messages": total}`. Only customers with at least one extra message are listed. It must work on any pair of exports in this shape, not only last week's.

Then write Dana 3 to 5 sentences, for someone who doesn't read code: how many customers were affected and how badly, why it happened, what is fixed, and what Dana should do or know next. You'll hand this message in when you submit.
