"""The model interface. Production passes in an HTTP client; tests and the command line use FakeModel."""
import threading
from dataclasses import dataclass


@dataclass(frozen=True)
class Request:
    model: str
    system: str
    prompt: str
    temperature: float
    max_tokens: int


@dataclass(frozen=True)
class Completion:
    text: str
    input_tokens: int
    output_tokens: int


class ModelError(Exception):
    pass


class BadRequest(ModelError):
    """The provider rejected the request as invalid."""


class ServerError(ModelError):
    pass


class RateLimited(ModelError):
    def __init__(self, message="rate limited", retry_after=None):
        super().__init__(message)
        self.retry_after = retry_after


class FakeModel:
    """Answers from `reply(request)`, and keeps every request it was asked."""

    def __init__(self, reply=None):
        self.reply = reply or (lambda request: request.prompt.split()[-1])
        self.requests = []
        self._lock = threading.Lock()

    def complete(self, request):
        with self._lock:
            self.requests.append(request)
        text = self.reply(request)
        return Completion(text, len(request.system.split()) + len(request.prompt.split()), len(text.split()))
