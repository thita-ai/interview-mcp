from . import test_old_cards


class OldHistory(test_old_cards.OldCards):
    test_old_pins_still_work = test_old_pins_are_not_shortened = test_processor_holds_the_typed_string = None

    def change(self, stored, pin):
        return self.post(f"cards/{self.cards[stored]}/pin", {"pin": pin}, "PATCH")[0]

    def test_current_pin_of_an_old_card_is_on_record(self):
        self.assertEqual(self.change(4831, "4831"), 409)

    def test_it_stays_on_record_after_later_changes(self):
        self.assertEqual(self.change(123, "5927"), 200)
        self.assertEqual(self.change(123, "0123"), 409)
        self.assertEqual(self.change(123, "6048"), 200)
        self.assertEqual(self.change(123, "0123"), 409)
        self.assertEqual(self.change(123, "7159"), 200)
        self.assertEqual(self.change(123, "0123"), 200)
