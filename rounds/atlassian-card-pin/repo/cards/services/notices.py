from customers.models import Notice


def _tell(card, text):
    Notice.objects.create(customer_id=card.account.customer_id, text=text)


def pin_changed(card):
    _tell(card, f"The PIN for your card ending {card.last4} was changed. Not you? Freeze the card now.")


def card_blocked(card):
    _tell(card, f"Your card ending {card.last4} is blocked after too many wrong PINs.")


def card_replaced(old, new):
    _tell(new, f"Your card ending {old.last4} was replaced by one ending {new.last4}.")
