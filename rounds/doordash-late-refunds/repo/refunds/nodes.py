class Node:
    """One step of a workflow. run() returns the outcome that picks the next edge, or None if there is one way out."""

    name = ""

    def run(self, order_id, services):
        raise NotImplementedError


class Start(Node):
    name = "START"


class End(Node):
    name = "END"


class IsLate(Node):
    name = "IS_LATE"


class FullRefund(Node):
    name = "FULL_REFUND"


NODE_TYPES = {cls.name: cls for cls in (Start, End, IsLate, FullRefund)}
