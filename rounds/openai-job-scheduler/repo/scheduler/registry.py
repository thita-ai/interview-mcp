"""Handlers by name, with a note of how long each one last took."""
from .errors import UnknownHandler


class Registry:
    def __init__(self, clock):
        self._clock = clock
        self._handlers = {}
        self.durations = {}

    def register(self, name, handler):
        if not callable(handler):
            raise TypeError(f"the handler for {name} isn't callable")

        def timed(payload):
            started = self._clock.now()
            try:
                return handler(payload)
            finally:
                self.durations[name] = self._clock.now() - started

        self._handlers[name] = timed

    def get(self, name):
        try:
            return self._handlers[name]
        except KeyError:
            raise UnknownHandler(f"no handler called {name}") from None

    def names(self):
        return sorted(self._handlers)
