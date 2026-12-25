"""Two of the complaints, and a few things that already work."""
from tests.base import EMAIL, make, payment, settle, texts


def test_large_payment_is_told_by_text_and_email():
    clock, queue, gateway, service = make()
    queue.publish(payment(clock, "m-1", "t-1"))
    service.tick()
    assert len(texts(gateway)) == 1
    assert len(gateway.received_by(EMAIL)) == 1


def test_payment_published_again_is_told_once():
    clock, queue, gateway, service = make()
    message = payment(clock, "m-1", "t-1")
    queue.publish(message)
    service.tick()
    clock.advance(minutes=2)
    queue.publish({**message, "message_id": "m-2"})
    service.tick()
    assert len(texts(gateway)) == 1


def test_slow_provider_does_not_mean_two_texts():
    clock, queue, gateway, service = make()
    gateway.fail_next("sms", timeout=True, delivered=True)
    queue.publish(payment(clock, "m-1", "t-1"))
    settle(clock, service)
    assert len(texts(gateway)) == 1


def test_refused_text_is_sent_later():
    clock, queue, gateway, service = make()
    gateway.fail_next("sms")
    queue.publish(payment(clock, "m-1", "t-1"))
    settle(clock, service)
    assert len(texts(gateway)) == 1


def test_small_payment_at_home_is_quiet():
    clock, queue, gateway, service = make()
    queue.publish(payment(clock, "m-1", "t-1", amount=1_200))
    service.tick()
    assert gateway.delivered == []
