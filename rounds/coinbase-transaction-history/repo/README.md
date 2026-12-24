# Ledger service

Read-only API over customers' transaction history. The web and mobile apps page through it, and so does the export tool that
customers use at tax time, so a missing or doubled row is a serious fault.

## Run it

    .venv/bin/python manage.py test
    .venv/bin/python manage.py migrate && .venv/bin/python manage.py seed_demo && .venv/bin/python manage.py runserver

## Signing in

Send `Authorization: Bearer <token>`. Errors look like `{"error": "message"}`. Another user's account is a 404.

## Endpoints

| Request | Result |
|---|---|
| `GET /api/accounts` | Your accounts |
| `GET /api/accounts/<id>/balances` | Completed totals by asset, in USD cents |
| `GET /api/accounts/<id>/transactions` | A page of history, newest first |
| `GET /api/transactions/<id>` | One transaction |

A transaction has `id`, `type` (`buy`, `sell`, `send`, `receive`), `asset`, `amount_cents`, `status`, `counterparty`
(a name, or null), `fee_cents` (all its fees added up), `note` and `created_at`.

Asset symbols are upper-case and matched exactly: `btc` is not `BTC`.

## Paging

`?limit=` is 1 to 100 and 20 if left out. The answer is `{"transactions": [...], "next_cursor": "..." or null}`.
Send `next_cursor` back as `?cursor=` for the next page. It is null when there is nothing more.

Clients treat a cursor as an opaque string. Its contents are ours to change. An empty `?cursor=` is the same as none:
the first page.

Following `next_cursor` to the end shows every transaction that existed when you started, each exactly once, in order.
Transactions recorded while you are paging may or may not show up, but they never cause a repeat or a gap.
A value that isn't a cursor gets a 400.
