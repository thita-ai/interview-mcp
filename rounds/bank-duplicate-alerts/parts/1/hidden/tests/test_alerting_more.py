"""What the customer should get, from the README."""
from tests.base import EMAIL, make, payment, settle, texts


class TestRealPayments:
    def test_identical_payments_are_two_transactions(self):
        clock, queue, gateway, service = make()
        queue.publish(payment(clock, "m-1", "t-1"))
        service.tick()
        clock.advance(minutes=1)
        queue.publish(payment(clock, "m-2", "t-2"))
        service.tick()
        assert len(texts(gateway)) == 2
        assert len(gateway.received_by(EMAIL)) == 2

    def test_identical_payments_in_one_batch(self):
        clock, queue, gateway, service = make()
        queue.publish(payment(clock, "m-1", "t-1"))
        queue.publish(payment(clock, "m-2", "t-2"))
        service.tick()
        assert len(texts(gateway)) == 2

    def test_one_payment_can_match_two_rules(self):
        clock, queue, gateway, service = make()
        queue.publish(payment(clock, "m-1", "t-1", country="FR"))
        service.tick()
        assert len(texts(gateway)) == 2
        assert len(gateway.received_by(EMAIL)) == 2


class TestRepublished:
    def test_republished_hours_later(self):
        clock, queue, gateway, service = make()
        message = payment(clock, "m-1", "t-1")
        queue.publish(message)
        service.tick()
        clock.advance(hours=5)
        queue.publish({**message, "message_id": "m-9"})
        service.tick()
        assert len(texts(gateway)) == 1

    def test_republished_payment_does_not_count_as_another(self):
        clock, queue, gateway, service = make()
        first = payment(clock, "m-1", "t-1", amount=900)
        queue.publish(first)
        clock.advance(minutes=1)
        queue.publish(payment(clock, "m-2", "t-2", amount=900))
        queue.publish({**first, "message_id": "m-3"})
        service.tick()
        assert texts(gateway) == []

    def test_every_message_is_acknowledged(self):
        clock, queue, gateway, service = make()
        message = payment(clock, "m-1", "t-1")
        for message_id in ("m-1", "m-2", "m-3"):
            queue.publish({**message, "message_id": message_id})
            service.tick()
        assert queue.unacknowledged == 0
        assert queue.acknowledged == ["m-1", "m-2", "m-3"]


class TestSending:
    def test_timeout_that_lost_the_text_is_retried(self):
        clock, queue, gateway, service = make()
        gateway.fail_next("sms", timeout=True, delivered=False)
        queue.publish(payment(clock, "m-1", "t-1"))
        settle(clock, service)
        assert len(texts(gateway)) == 1
        assert len(gateway.received_by(EMAIL)) == 1

    def test_failed_email_does_not_repeat_the_text(self):
        clock, queue, gateway, service = make()
        gateway.fail_next("email")
        gateway.fail_next("email")
        queue.publish(payment(clock, "m-1", "t-1"))
        settle(clock, service)
        assert len(texts(gateway)) == 1
        assert len(gateway.received_by(EMAIL)) == 1

    def test_slow_twice_over(self):
        clock, queue, gateway, service = make()
        gateway.fail_next("sms", timeout=True, delivered=True)
        gateway.fail_next("sms", timeout=True, delivered=True)
        gateway.fail_next("email", timeout=True, delivered=True)
        queue.publish(payment(clock, "m-1", "t-1"))
        settle(clock, service)
        assert len(texts(gateway)) == 1
        assert len(gateway.received_by(EMAIL)) == 1


class TestRapidSpending:
    def test_told_once_at_the_third_payment(self):
        clock, queue, gateway, service = make()
        for n in range(1, 5):
            queue.publish(payment(clock, f"m-{n}", f"t-{n}", amount=900))
            service.tick()
            clock.advance(minutes=1)
        assert len(texts(gateway)) == 1
        assert "several payments" in texts(gateway)[0]
