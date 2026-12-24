class Workflow:
    """A graph of steps, as described in the README."""

    def __init__(self):
        self.nodes = {}
        self.edges = {}

    @classmethod
    def from_text(cls, text):
        raise NotImplementedError

    def start(self):
        raise NotImplementedError
