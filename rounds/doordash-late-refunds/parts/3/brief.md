This went to production and the other services are not reliable. Also, one order often gets the same ticket more than
once: the customer taps twice, an agent opens it at the same moment, or someone re-runs a run that failed. Make it safe:

- A call that raises `Unavailable` or `NoReply` is tried again, so that it succeeds if any of three attempts gets an
  answer. After the third try of a request, give up on it. If you wait between attempts, keep it well under a second.
- If a lookup, cancel or refund still has no answer, the run returns `failed` and goes no further.
- A message that can't be sent does not undo or fail a refund.
- If a refund went through but the run never heard back, running it again still sends the customer their message.
- However many runs there are for an order, one after another or at the same time, the customer is never paid more than the
  money rules allow and never gets two messages about one refund. Running a failed run again later must be safe.

What a repeated run reports is your choice. One process serves all tickets, and runs happen on threads.
