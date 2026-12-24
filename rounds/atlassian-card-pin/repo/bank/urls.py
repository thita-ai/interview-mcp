from django.urls import path

from cards import views as cards
from customers import views as customers

urlpatterns = [
    path("api/accounts", customers.accounts),
    path("api/accounts/<int:account_id>/entries", customers.entries),
    path("api/notices", customers.notices),
    path("api/cards", cards.cards),
    path("api/cards/<int:card_id>", cards.card),
    path("api/cards/<int:card_id>/pin", cards.pin),
    path("api/cards/<int:card_id>/pin/verify", cards.verify_pin),
    path("api/cards/<int:card_id>/withdrawals", cards.withdrawals),
    path("api/cards/<int:card_id>/freeze", cards.freeze),
    path("api/cards/<int:card_id>/replace", cards.replace),
]
