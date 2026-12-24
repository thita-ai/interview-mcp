def transaction_json(txn):
    return {
        "id": txn.id,
        "type": txn.type,
        "asset": txn.asset.symbol,
        "amount_cents": txn.amount_cents,
        "status": txn.status,
        "counterparty": txn.counterparty.name if txn.counterparty else None,
        "fee_cents": sum(fee.amount_cents for fee in txn.fees.all()),
        "note": txn.note,
        "created_at": txn.created_at.isoformat(timespec="milliseconds"),
    }
