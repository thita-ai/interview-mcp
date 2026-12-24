# Datasets

One JSON object per line: `id`, `vars`, and optionally `expected` and `tags`. Ids are unique within a file.

`datasets/support.jsonl` is made up and safe to share. To test against real traffic, export tickets into
`datasets/private/`. Those are customers' own words, with names and order details in them: they stay on your machine and
on the CI runner, and are never committed or pasted into an issue.
