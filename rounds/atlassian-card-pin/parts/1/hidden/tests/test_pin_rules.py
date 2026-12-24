import secrets
from unittest import mock

from cards import processor
from customers.models import Notice

from .fresh import Api


class Rules(Api):
    def refused(self, *values):
        card = self.new_card()
        self.assertEqual(self.change(card, "4831"), 200)
        for value in values:
            with self.subTest(value=value):
                self.assertEqual(self.change(card, value), 400)
        self.assertTrue(self.valid(card, "4831"))

    def test_wrong_length(self):
        self.refused("", "1", "123", "12345", "01234")

    def test_other_characters(self):
        self.refused("12a4", "-123", "+123", " 123", "123 ", "1.23", "4821\n", "١٢٣٤", "１２３４", "²345")

    def test_digit_used_twice(self):
        self.refused("1123", "1213", "1231", "9009", "7777", "0000")

    def test_not_a_string(self):
        self.refused(4821, None, True, ["4", "8", "2", "1"], {"pin": "4821"})

    def test_missing_or_broken_body(self):
        card = self.new_card()
        for data in ({}, "not json", "[]", '"4821"'):
            with self.subTest(data=data):
                self.assertEqual(self.call("PATCH", f"cards/{card['id']}/pin", data)[0], 400)

    def test_good_pins_are_taken(self):
        card = self.new_card()
        for value in ("4821", "9876", "1234"):
            with self.subTest(value=value):
                self.assertEqual(self.change(card, value), 200)
                self.assertTrue(self.valid(card, value))


class Untouched(Api):
    def state(self, card):
        return self.call("GET", f"cards/{card['id']}")[1], list(processor.sent), Notice.objects.count()

    def test_refusal_leaves_a_blocked_card_blocked(self):
        card = self.new_card()
        self.assertEqual(self.change(card, "4831"), 200)
        for _ in range(3):
            self.valid(card, "9999")
        before = self.state(card)
        self.assertEqual(before[0]["status"], "blocked")
        self.assertEqual(self.change(card, "1111"), 400)
        self.assertEqual(self.state(card), before)

    def test_refusal_keeps_the_count_of_wrong_tries(self):
        card = self.new_card()
        self.assertEqual(self.change(card, "4831"), 200)
        self.valid(card, "9999")
        self.valid(card, "9999")
        before = self.state(card)
        self.assertEqual(self.change(card, "12"), 400)
        self.assertEqual(self.state(card), before)


class Everywhere(Api):
    def test_processor_gets_the_typed_string(self):
        card = self.new_card()
        self.assertEqual(self.change(card, "0482"), 200)
        self.assertEqual(processor.sent[-1][1], "0482")

    def accepted(self, card, pin):
        """Saying no with `valid: false` or with a 400 are both fine."""
        return self.call("POST", f"cards/{card['id']}/pin/verify", {"pin": pin})[1].get("valid") is True

    def test_verify_wants_the_exact_string(self):
        card = self.new_card()
        self.assertEqual(self.change(card, "0482"), 200)
        self.assertTrue(self.valid(card, "0482"))
        self.assertFalse(self.accepted(card, "482"))
        self.assertTrue(self.valid(card, "0482"))
        self.assertFalse(self.accepted(card, "00482"))

    def test_cash_wants_the_exact_string(self):
        card = self.new_card()
        self.assertEqual(self.change(card, "0482"), 200)
        path = f"cards/{card['id']}/withdrawals"
        self.assertEqual(self.call("POST", path, {"pin": "482", "amount_cents": 100})[0] in (400, 403), True)
        self.assertEqual(self.call("POST", path, {"pin": "0482", "amount_cents": 100})[0], 201)

    def test_replacement_keeps_the_exact_pin(self):
        card = self.new_card()
        self.assertEqual(self.change(card, "0482"), 200)
        status, new = self.call("POST", f"cards/{card['id']}/replace")
        self.assertEqual((status, processor.sent[-1][1]), (201, "0482"))
        self.assertTrue(self.valid(new, "0482"))

    def test_first_pin_is_four_characters(self):
        real, first = secrets.randbelow, [True]

        def low_once(n):
            if first:
                first.pop()
                return min(123, n - 1)
            return real(n)

        with mock.patch("secrets.randbelow", low_once):
            card = self.new_card()
        self.assertRegex(card["pin"], r"\A[0-9]{4}\Z")
        self.assertEqual(processor.sent[-1][1], card["pin"])
        self.assertTrue(self.valid(card, card["pin"]))
