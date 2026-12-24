Customers change their card PIN with `PATCH /api/cards/<id>/pin`. Today it takes almost anything. Add these rules for a new PIN:

- exactly four digits
- digits only, 0 to 9
- no digit used twice

A PIN that breaks a rule, is missing or is not a JSON string gets 400 with an `error` message. A refused request changes nothing: not the card, not what the processor holds, and no message to the customer. A PIN that passes must work everywhere the app uses PINs.

The rules apply when a PIN is changed. Cards already issued keep their PINs, even ones that break the new rules, and go on working.

That includes the cash machines: once your change is deployed, the processor must hold the right PIN for every active card,
those issued before today too. A deploy runs the migrations and nothing else.

Nothing tests PIN changes yet. Write those tests too. Read `README.md` first.
