Support says a ticket takes 10 to 20 seconds and customers give up. In production each call to another service takes 1 to
4 seconds. Work out where a run spends its time, then fix it:

- The order lookup and the ETA lookup don't depend on each other. Neither should wait for the other.
- The customer should get the result once the money is settled. Sending the message must not hold up the answer, though it
  must still be sent.
- When nothing fails and no other run is going on, a run calls `get_order` once and `get_eta` once.

Everything from earlier parts still has to work.
