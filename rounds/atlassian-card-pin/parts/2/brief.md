Stop customers going back to a recent PIN.

- A new PIN can't be any of the card's last three PINs. The current one counts as one of the three. Refuse with 409 and, as before, change nothing.
- A refused request is not a PIN the card has had.
- The history belongs to the card and goes with it when the card is replaced.
- For cards already in the database, the only PIN on record is the current one. History builds from there.

Add tests for this as well.
