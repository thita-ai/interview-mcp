from .fresh import Api


class History(Api):
    def card_with(self, *pins):
        card = self.new_card()
        for pin in pins:
            self.assertEqual(self.change(card, pin), 200)
        return card

    def test_last_three_are_refused(self):
        card = self.card_with("4831", "5927", "6048")
        for pin in ("6048", "5927", "4831"):
            with self.subTest(pin=pin):
                self.assertEqual(self.change(card, pin), 409)
        self.assertTrue(self.valid(card, "6048"))

    def test_fourth_back_is_allowed(self):
        card = self.card_with("4831", "5927", "6048", "7159")
        self.assertEqual(self.change(card, "4831"), 200)
        self.assertEqual(self.change(card, "5927"), 200)

    def test_first_pin_counts(self):
        for _ in range(60):
            card = self.new_card()
            first = f"{int(card['pin']):04d}"
            if len(set(first)) == 4:
                break
        self.assertEqual(self.change(card, first), 409)
        self.assertEqual(self.change(card, "4831" if first != "4831" else "5927"), 200)
        self.assertEqual(self.change(card, first), 409)

    def test_refusals_do_not_push_pins_out(self):
        card = self.card_with("4831", "5927", "6048")
        for bad in ("1111", "12", "4831", "5927", "6048"):
            self.assertIn(self.change(card, bad), (400, 409))
        self.assertEqual(self.change(card, "4831"), 409)

    def test_a_refusal_changes_nothing(self):
        card = self.card_with("4831", "5927")
        for _ in range(3):
            self.valid(card, "9999")
        before = self.call("GET", f"cards/{card['id']}")[1], self.call("GET", "notices")[1]
        self.assertEqual(self.change(card, "4831"), 409)
        self.assertEqual((self.call("GET", f"cards/{card['id']}")[1], self.call("GET", "notices")[1]), before)

    def test_leading_zero_pins_are_remembered(self):
        card = self.card_with("0482", "5927")
        self.assertEqual(self.change(card, "0482"), 409)

    def test_each_card_has_its_own(self):
        self.card_with("4831")
        other = self.new_card()
        self.assertEqual(self.change(other, "4831"), 200)


class Replacement(Api):
    def test_history_follows_the_card(self):
        card = self.new_card()
        for pin in ("4831", "5927", "6048"):
            self.assertEqual(self.change(card, pin), 200)
        for _ in range(2):
            status, card = self.call("POST", f"cards/{card['id']}/replace")
            self.assertEqual(status, 201)
        for pin in ("6048", "5927", "4831"):
            with self.subTest(pin=pin):
                self.assertEqual(self.change(card, pin), 409)
        self.assertEqual(self.change(card, "7159"), 200)
        self.assertEqual(self.change(card, "4831"), 200)
