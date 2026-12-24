class Workflow:
    """A graph of steps, as described in the README."""

    def __init__(self, edges):
        self.edges = edges      # {(step, outcome or None): next step}

    @classmethod
    def from_text(cls, text):
        edges = {}
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            source, target = (x.strip() for x in line.split("->"))
            step, _, outcome = source.partition(":")
            edges[step, outcome or None] = target
        return cls(edges)

    def next(self, step, outcome):
        return self.edges[step, outcome]
