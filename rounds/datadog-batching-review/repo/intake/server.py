"""The HTTP API, without the socket handling."""
import asyncio
import json
import logging
from dataclasses import dataclass, field

from . import models
from .auth import Unauthorized
from .processors.base import Overloaded
from .store.errors import StoreError

log = logging.getLogger("intake.server")


@dataclass
class Response:
    status: int
    body: str = ""
    headers: dict = field(default_factory=dict)


def error(status, message, **headers):
    return Response(status, json.dumps({"error": message}), headers)


class Server:
    def __init__(self, config, keys, limiter, processor, metrics, clock):
        self.config = config
        self.keys = keys
        self.limiter = limiter
        self.processor = processor
        self.metrics = metrics
        self.clock = clock
        self.accepting = True
        self.in_flight = 0

    async def handle(self, method, path, headers, body):
        if method == "GET" and path == "/health":
            return Response(200 if self.accepting else 503, "ok")
        if method == "GET" and path == "/metrics":
            return Response(200, self.metrics.render())
        if method != "POST" or path != "/v1/logs":
            return error(404, "not found")
        if not self.accepting:
            return error(503, "shutting down", **{"Retry-After": "1"})
        self.in_flight += 1
        try:
            return self._accept(headers, body)
        finally:
            self.in_flight -= 1

    def _accept(self, headers, body):
        try:
            tenant = self.keys.tenant_for(headers)
        except Unauthorized as err:
            return error(401, str(err))
        if not self.limiter.allow(headers["x-api-key"]):
            return error(429, "too many requests", **{"Retry-After": "1"})
        if len(body) > self.config.max_body_bytes:
            return error(413, "body too large")
        try:
            record = models.parse(body, tenant, self.clock.now(), self.config)
        except models.Invalid as err:
            return error(400, str(err))
        try:
            self.processor.submit(record)
        except (Overloaded, StoreError) as err:
            log.warning("could not take a record: %s", err)
            return error(503, "try again", **{"Retry-After": "1"})
        self.metrics.incr("intake_records_accepted_total", tenant=tenant)
        return Response(202, json.dumps({"id": record.id}))

    def stop_accepting(self):
        self.accepting = False

    async def wait_idle(self):
        while self.in_flight:
            await asyncio.sleep(0.05)
