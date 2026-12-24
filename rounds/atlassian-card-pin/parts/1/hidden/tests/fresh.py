from django.contrib.auth.hashers import PBKDF2PasswordHasher

from .base import ApiTest

# Answers that hash PINs must fit the time limit. Only the work factor changes: the hashers allowed are the ones in settings.
PBKDF2PasswordHasher.iterations = 1000

# The PINs these tests choose. A card that happens to be issued with one of them is swapped for another.
CHOSEN = {"4831", "5927", "6048", "7159", "4821", "9876", "1234", "0482"}


class Api(ApiTest):
    def new_card(self):
        card = super().new_card()
        while str(card["pin"]).zfill(4) in CHOSEN:
            card = super().new_card()
        return card
