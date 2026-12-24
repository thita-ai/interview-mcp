"""Stand-in for the card processor's SDK. Cash machines check the PIN with the processor, not with us.

The real client has the same single call. Don't change this file.
"""

sent = []  # (card token, pin) for every PIN handed to the processor, newest last


def load_pin(token: str, pin: str) -> None:
    sent.append((token, pin))
