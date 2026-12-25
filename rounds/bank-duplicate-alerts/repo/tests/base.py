"""A customer, a queue and a provider to try things on."""
import json
from datetime import timezone

from riskalerts import Customer, Directory, FakeClock, MessageQueue, RiskService, SimulatedGateway

PHONE, EMAIL = "07700900001", "sam@example.com"


def make(**settings):
    clock = FakeClock()
    queue, gateway = MessageQueue(), SimulatedGateway(clock)
    customer = Customer("c-1", "Sam Reid", phone=PHONE, email=EMAIL, **settings)
    return clock, queue, gateway, RiskService(clock, queue, gateway, Directory([customer]))


def payment(clock, message_id, txn_id, amount=90_000, country="GB"):
    return {"message_id": message_id, "txn_id": txn_id, "type": "card.purchase", "customer_id": "c-1",
            "amount_minor": amount, "merchant": "Orbit Electrics", "country": country,
            "occurred_at": clock.now().astimezone(timezone.utc).isoformat()}


def texts(gateway):
    return gateway.received_by(PHONE)


def settle(clock, service):
    """Let every retry come due."""
    for _ in range(8):
        service.tick()
        clock.advance(minutes=10)


COLUMNS = "time,status,channel,customer_id,rule,alert_id,message_id\n"


def exports(tmp_path, deliveries, rows):
    """deliveries: (message_id, txn_id). rows: (channel, customer_id, alert_id, message_id)."""
    queue, report = tmp_path / "deliveries.jsonl", tmp_path / "provider_report.csv"
    queue.write_text("".join(json.dumps({"message_id": m, "txn_id": t}) + "\n" for m, t in deliveries), encoding="utf-8")
    report.write_text(COLUMNS + "".join(f"2026-09-01T10:00:00Z,delivered,{channel},{customer},large_amount,{alert},{message}\n"
                                        for channel, customer, alert, message in rows), encoding="utf-8")
    return queue, report


def impact(deliveries, report):
    from riskalerts.report import impact as theirs      # written in part 2
    return theirs(deliveries, report)
