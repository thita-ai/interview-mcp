# Delivery costs

A company pays its drivers for the time they spend on deliveries. You build the part that works out what it owes, in four parts. You start from an empty `tracker.py`. Each part adds rules, and the rules of earlier parts keep holding.

Put a class called `DeliveryTracker` in `tracker.py`. It is created with no arguments. How you model drivers and deliveries behind it, and whether you split it into more files, is your choice.

These hold in every part:

- **Driver ids** are strings.
- **Times** are whole seconds (Unix time), passed as `int`. Nothing reads the real clock.
- **Rates** are whole cents per hour, passed as a positive `int`.
- **Amounts of money** are returned as `int` cents. The exact cost of a delivery can fall between two cents: it is rounded to the nearest cent, and exactly half a cent goes up. Each delivery is rounded once, on its own, and totals are sums of those rounded amounts.
- **Bad input** raises `ValueError` and changes nothing. Each part names what counts as bad. Nothing else is tested, so you may assume values have the types above.
- Use the standard library.

The part you are on was given to you in the chat. Ask to see it again if you need to.

Run the tests with `.venv/bin/python -m pytest`.
