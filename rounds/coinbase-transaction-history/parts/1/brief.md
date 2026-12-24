This is the transaction history API of a crypto exchange. Three reports came in:

1. A customer's tax export is missing transactions. Many of their rows were imported from another exchange.
2. A support engineer pasted a damaged link and the API answered 500.
3. The mobile team sometimes gets a `next_cursor` that leads to an empty page.

Find and fix what's behind them, so that paging keeps the promises in `README.md`.

Cursors that are already out there do not need to keep working after your change.
