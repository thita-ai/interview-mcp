def code(lock_id, digits):
    return f"code/{lock_id}/{digits}"


def booking(booking_id):
    return f"booking/{booking_id}/"


def booking_entry(booking_id, lock_id, digits):
    return f"{booking(booking_id)}{lock_id}/{digits}"


def lock(lock_id):
    return f"lock/{lock_id}"


def wrong_tries(lock_id):
    return f"wrong/{lock_id}"


def audit(lock_id, at, entry_id):
    return f"audit/{lock_id}/{at:.3f}/{entry_id}"
