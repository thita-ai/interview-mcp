# Doors

Door codes for short stays. A guest gets a code for the locks of their booking and types it on the keypad.

## What we promise

- A code works from the start of the stay until 15 minutes after the end. Guests often run late on the last morning.
- **A cancelled or revoked code is refused from the moment the cancel or revoke call returns.** Hosts rely on this
  when they turn somebody away.
- A door never opens unless we have confirmed the code. If we can't check it, the answer is "try again". Locks also
  keep the current guest's code in their own memory and use it when they can't reach us at all, so nobody is stranded.
- Doors, cancellations and revocations keep working while one store node is down (we patch them one at a time).
- After 5 wrong codes in 15 minutes a keypad stops answering until the 15 minutes are over.
- Codes are secrets. They are never written to logs or to the door history.
- The keypad doesn't say why a code was refused.
- A lock gives up waiting for us after 1 second.

## Who may do what

| Action | Who |
|---|---|
| See a booking's codes | that booking's guest |
| Revoke a code, see a door's history, extend a stay | the host of the lock (of every lock of the booking, for a stay) |

A stay can only be extended, never shortened: the new end must be later than the current one, and the whole stay
still can't be longer than 90 days.

## Screens

The guest's list of codes and the host's door history are for reading. Both may be a few seconds out of date.

## Processes

| Process | Instances | Does |
|---|---|---|
| gateway | 6 | answers the locks (`doors/gateway.py`) |
| api | 4 | guest app and host dashboard (`doors/api.py`) |
| worker | 2 | booking events (`doors/worker.py`) |
| nightly job | 1 | removes old codes (`doors/jobs.py`) |

They run on separate machines and share only the store. Any request can reach any instance.

The worker acknowledges a booking event when the handler returns. If it raises, the event is delivered again, and
after eight failures it goes to a dead-letter list that pages the on-call person. Handlers must be safe to run twice.

## The store

A replicated key-value store with three nodes, reached through `store/client.py`.

- A write returns once as many nodes as its level needs have it: `ONE` 1, `QUORUM` 2, `ALL` 3. The rest catch up
  afterwards, usually within seconds, longer if a node is down or busy.
- A read asks that many nodes and returns the newest answer it gets. A read sees a finished write for certain only
  if the two levels together add up to more than three.
- A request can time out. A write that timed out may still have happened.
- `put` overwrites whatever is there. To change a row based on what you read from it, use `update_if`, and read
  again if it returns False.
- `put` and `delete` are safe to retry: every attempt carries the same timestamp. `increment` is not.
- A `QUORUM` read takes about 4 ms normally and about 40 ms at the 99th percentile. Each attempt times out after 250 ms.

## Running the tests

    python3 -m unittest
