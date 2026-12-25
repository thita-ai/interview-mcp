"""A plain record of what the service did, for the support desk and the auditors."""


class AuditLog:
    def __init__(self, clock):
        self._clock = clock
        self.lines = []

    def record(self, what, **details):
        self.lines.append({"at": self._clock.now().isoformat(), "what": what, **details})

    def of(self, what):
        return [line for line in self.lines if line["what"] == what]

    def for_alert(self, alert_id):
        return [line for line in self.lines if line.get("alert_id") == alert_id]
