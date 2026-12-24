Production is timing out. `logs/slow_requests.log` has a sample from this morning.

A page of history must take at most 8 database queries, however many rows it holds (up to 100), with any sort and filters.
The answers must stay the same as now.

Sorting by amount also has to hold up on an account with hundreds of thousands of rows: the work the database does for the first
page of `sort=amount` with no filters must not grow with the size of the account or of the table. We check this by counting SQLite's
steps on a small account and on a much larger one, not by timing. Schema changes ship as a migration.
