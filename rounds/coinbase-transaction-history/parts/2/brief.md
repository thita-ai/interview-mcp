Customers want to narrow and reorder their history. Add to `GET /api/accounts/<id>/transactions`:

- `type`: one of `buy`, `sell`, `send`, `receive`
- `asset`: a symbol such as `BTC`, matched exactly; one with no rows gives an empty page
- `sort`: `newest` (the default) or `amount`, which puts the largest `amount_cents` first

They combine, and paging keeps every promise in `README.md` for the rows that match. An unknown `type` or `sort` gets a 400.

A cursor belongs to the sort and filters it was made with. Sent with different ones, answer 400. `limit` may change from page to page.
