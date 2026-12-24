# Batching

## Why

Today each request writes one record and waits for the store, about 25 ms. The write runs on the server's event
loop, so an instance handles about 40 records a second and everything else queues behind it.

## How it works

1. `submit` adds the record to an in-memory buffer. The store write happens later, on another thread.
2. `submit` hands the buffer to the writer once it has 40 records, would pass the byte limit, or is more than
   2 seconds old.
3. One writer thread takes batches in order and writes each in a single store request.
4. A failed write is tried again with exponential backoff, using the shared retry helper.
5. At most 250 full batches wait for the writer.

## Settings

| Variable | Default | |
|---|---|---|
| `INTAKE_BATCHING` | 1 | 0 goes back to one write per record |
| `INTAKE_BATCH_MAX_RECORDS` | 40 | |
| `INTAKE_BATCH_MAX_BYTES` | 1000000 | the store refuses requests over 1 MiB |
| `INTAKE_BATCH_MAX_WAIT` | 2.0 | seconds |
| `INTAKE_BATCH_QUEUE_SIZE` | 250 | batches |

## Watching it

- `intake_batch_queue_depth`: batches waiting for the writer.
- `intake_batch_write_seconds`: how long each batch took to write, retries included.

## Rolling back

Set `INTAKE_BATCHING=0` and restart. The one-at-a-time processor is unchanged.
