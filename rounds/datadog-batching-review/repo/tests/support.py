import asyncio
import json

from intake import app
from intake.clock import ManualClock
from intake.config import Config
from intake.store.memory import MemoryTransport


def service(**settings):
    config = Config(api_keys={"k-acme": "acme", "k-globex": "globex"}, retry_base_delay=0, **settings)
    transport, clock = MemoryTransport(), ManualClock()
    server, processor = app.build(config, transport, clock)
    return server, processor, transport, clock


def post(server, message="hello", key="k-acme", **extra):
    body = json.dumps({"service": "checkout", "message": message, **extra}).encode()
    return asyncio.run(server.handle("POST", "/v1/logs", {"x-api-key": key}, body))
