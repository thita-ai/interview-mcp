# Card service

The part of a retail bank's app that deals with debit cards: issuing, PINs, freezing, replacing and in-app cash.
This file says how the API behaves. Changes to the database ship as new migrations.

## Run it

    .venv/bin/python manage.py test

## Who calls this

The only client is the bank's phone app. Its screens, the four-digit PIN keypad among them, are the ones it launched with.

## Signing in

Send `Authorization: Bearer <token>`. Errors look like `{"error": "message"}`.
A card or account that belongs to someone else is a 404.

## PINs

Customers set and type PINs on a keypad. In the API a PIN is always a JSON string of the keys pressed, such as `"4831"`.
A PIN is never returned, except once when the card is issued.

The processor runs the cash machines. It must be given every card's PIN, the same string the customer types.

## Endpoints

| Request | Result |
|---|---|
| `GET /api/cards`, `GET /api/cards/<id>` | `id`, `account`, `last4`, `status`, `failed_pin_attempts`, `daily_limit_cents` |
| `POST /api/cards` with `{"account": id}` | 201, a new card with its first `pin` |
| `PATCH /api/cards/<id>/pin` with `{"pin": "..."}` | 200, the card. Also unblocks a blocked card. 409 if it is frozen or replaced |
| `POST /api/cards/<id>/pin/verify` with `{"pin": "..."}` | `{"valid": true}` only when the string is exactly the card's PIN |
| `POST /api/cards/<id>/withdrawals` with `{"pin": "...", "amount_cents": n}` | 201. 403 wrong PIN, 409 over the daily limit or the balance |
| `POST` or `DELETE /api/cards/<id>/freeze` | Freeze or unfreeze |
| `POST /api/cards/<id>/replace` | 201, the new card. It keeps the PIN |
| `GET /api/accounts`, `GET /api/accounts/<id>/entries`, `GET /api/notices` | Balances, statement lines, messages to the customer |

`daily_limit_cents` caps the cash taken from the account in any 24 hours, whichever card is used, so a replacement card
does not start the day again.

A card has four statuses: `active`, `frozen`, `blocked` and `replaced`. Three wrong PINs in a row block it.
