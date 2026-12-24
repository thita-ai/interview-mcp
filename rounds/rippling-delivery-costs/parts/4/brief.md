**Part 4 of 4: fast totals.** A dashboard now asks for the totals all day, and there are hundreds of thousands of deliveries.

`total_cost()`, `unpaid_cost()` and `record_delivery()` must not get noticeably slower as deliveries pile up (constant or logarithmic time). `pay_up_to` and `change_rate` may look through deliveries, though you should be ready to say how you would do better.

All the answers stay exactly as before.

Be ready to say what your choice costs, and what you would do if several processes wrote at once.
