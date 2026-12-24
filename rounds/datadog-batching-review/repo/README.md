# Intake

Customers' applications send us log records, one HTTP request per record. We store them so they can be searched.
About 300 customers send to it.

    POST /v1/logs     X-Api-Key: ...     {"service": "checkout", "level": "error", "message": "...", "attributes": {}}

| Answer | Meaning |
|---|---|
| 202 | accepted. The sender deletes its copy |
| 400, 401, 413 | the request is wrong. Don't send it again |
| 429, 503 | we can't take it now. Keep it and send it again |

## What we promise

- **Once we answer 202, the record gets stored.** That includes deploys and restarts: we store what we hold before
  we exit. (A machine that dies outright is out of scope.) A store outage of a few minutes must not lose records.
- A record is stored once. Customers are billed for every stored record.
- A record can be searched within 5 seconds of being accepted, when the store is healthy.
- When we can't keep up, we answer 503 and let senders hold the data. We don't hold an unlimited amount ourselves.
- `/health` answers while the process is able to serve. The orchestrator restarts an instance that misses three
  checks, two seconds apart.

## Capacity

Peak traffic is 8,000 records per second on each instance. An instance has one CPU and 512 MB of memory.

## Batching

Records are written to the store in batches from a background thread. See `docs/batching.md`.

## The store

- A request takes about 25 ms, whether it holds one record or many.
- A request may be at most 1 MiB (1,048,576 bytes) of JSON.
- If the store answers "unavailable", nothing in the request was written.
- A busy shard can turn away single records and store the rest. The answer lists the ones it turned away.
- It doesn't remove duplicates.

It is shared by all customers and indexes each record by its `tenant` field, so one request may mix customers.

## Metrics

| Metric | Meaning |
|---|---|
| `intake_records_accepted_total` | records we answered 202 for |
| `intake_records_stored_total` | records the store has confirmed |
| `intake_records_dropped_total` | accepted records we gave up on. Any increase pages the on-call person |

The on-call dashboard compares accepted with stored.

## Running

    INTAKE_API_KEYS=key:tenant python3 -m intake.app
    python3 -m unittest
