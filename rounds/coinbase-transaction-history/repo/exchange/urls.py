from django.urls import path

from ledger import views

urlpatterns = [
    path("api/accounts", views.accounts),
    path("api/accounts/<int:account_id>/balances", views.balances),
    path("api/accounts/<int:account_id>/transactions", views.transactions),
    path("api/transactions/<int:transaction_id>", views.transaction),
]
