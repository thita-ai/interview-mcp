"""Wires the service together. Run with: python -m intake.app"""
import asyncio
import logging

from . import http, lifecycle, processors
from .auth import Keys
from .clock import Clock
from .config import Config
from .limits import RateLimiter
from .metrics import Metrics
from .server import Server
from .store.client import StoreClient
from .store.memory import MemoryTransport


def build(config, transport=None, clock=None):
    clock = clock or Clock()
    metrics = Metrics()
    store = StoreClient(transport or MemoryTransport(delay=0.025))
    processor = processors.build(config, store, metrics, clock)
    server = Server(config, Keys(config.api_keys), RateLimiter(config.rate_per_second, clock), processor, metrics, clock)
    return server, processor


async def run():
    config = Config.from_env()
    server, processor = build(config)
    stop = lifecycle.stop_requested()
    listener = await http.serve(server, config.port)
    logging.getLogger("intake").info("listening on %d", config.port)
    await stop.wait()
    await lifecycle.shutdown(server, processor)
    listener.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run())
