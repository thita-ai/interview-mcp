from .base import ApiTest


class CardBasics(ApiTest):
    def test_new_card_is_active(self):
        card = self.new_card()
        self.assertEqual(self.call("GET", f"cards/{card['id']}")[1]["status"], "active")

    def test_frozen_card_cannot_change_pin(self):
        card = self.new_card()
        self.call("POST", f"cards/{card['id']}/freeze")
        self.assertEqual(self.change(card, "4831"), 409)

    def test_someone_elses_card(self):
        card = self.new_card()
        self.assertEqual(self.call("PATCH", f"cards/{card['id']}/pin", {"pin": "4831"}, who=self.ben)[0], 404)
