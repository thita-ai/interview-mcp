"""The words the customer reads. Legal signed these off, so change them with care."""
TEXTS = {
    "large_amount": "Harrowgate Bank: a payment of {amount} to {merchant}. Not you? Call us on the number on your card.",
    "abroad": "Harrowgate Bank: your card was used in {country} for {amount} at {merchant}. Not you? Call us.",
    "rapid_spending": "Harrowgate Bank: several payments in a few minutes, the latest {amount} to {merchant}. Not you? Call us.",
}


def render(rule, event):
    return TEXTS[rule].format(amount=event.amount, merchant=event.merchant, country=event.country)
