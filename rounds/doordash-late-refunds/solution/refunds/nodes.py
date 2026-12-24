"""Each step takes the run and returns the outcome that picks the next edge."""


def minutes_late(run):
    return run.eta() - run.order().promised_minute


def is_late(run):
    return "yes" if minutes_late(run) >= 10 else "no"


def lateness(run):
    late = minutes_late(run)
    return "very" if late >= 30 else "slightly" if late >= 10 else "on_time"


def is_delivered(run):
    return "yes" if run.order().delivered else "no"


def cancel_order(run):
    run.cancel()


def partial_refund(run):
    run.refund_up_to(30)


def full_refund(run):
    run.refund_up_to(100)


STEPS = {"START": lambda run: None, "IS_LATE": is_late, "LATENESS": lateness, "IS_DELIVERED": is_delivered,
         "CANCEL_ORDER": cancel_order, "PARTIAL_REFUND": partial_refund, "FULL_REFUND": full_refund}
