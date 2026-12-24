import threading


def watch_lookups(world):
    """Returns an event that is set if the order and the ETA are being looked up at the same moment."""
    meet, together = threading.Barrier(2, timeout=20), threading.Event()
    orders = world.services.orders

    def watched(real):
        def look_up(order_id):
            answer = real(order_id)
            if not together.is_set():
                try:
                    meet.wait()
                    together.set()
                except threading.BrokenBarrierError:
                    pass
            return answer
        return look_up

    orders.get_order, orders.get_eta = watched(orders.get_order), watched(orders.get_eta)
    return together
