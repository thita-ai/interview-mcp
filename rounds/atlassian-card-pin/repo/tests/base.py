import json

from django.test import TestCase

from cards import processor
from customers.models import Account, Customer


class ApiTest(TestCase):
    def setUp(self):
        processor.sent.clear()
        self.ana = Customer.objects.create(name="Ana", token="ana-token")
        self.ben = Customer.objects.create(name="Ben", token="ben-token")
        self.account = Account.objects.create(customer=self.ana, nickname="Everyday", balance_cents=100_000)

    def call(self, method, path, data=None, who=None):
        headers = {"Authorization": f"Bearer {(who or self.ana).token}"}
        body = data if isinstance(data, str) else json.dumps(data or {})
        with self.captureOnCommitCallbacks(execute=True):
            r = self.client.generic(method, "/api/" + path, body, content_type="application/json", headers=headers)
        return r.status_code, r.json()

    def new_card(self):
        status, card = self.call("POST", "cards", {"account": self.account.id})
        self.assertEqual(status, 201)
        return card

    def change(self, card, pin):
        return self.call("PATCH", f"cards/{card['id']}/pin", {"pin": pin})[0]

    def valid(self, card, pin):
        status, body = self.call("POST", f"cards/{card['id']}/pin/verify", {"pin": pin})
        self.assertEqual(status, 200)
        return body["valid"]
