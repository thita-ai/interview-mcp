"""Builds the three processes. Each runs on its own machines and shares nothing but the store."""
from store.client import Client

from .api import Api
from .audit import Audit
from .clock import Clock
from .codes import Codes
from .gateway import Gateway
from .lockout import Lockout
from .worker import Worker


def _base(cluster, clock):
    client = Client(cluster, clock)
    return client, Codes(client, clock), Audit(client, clock)


def gateway(cluster, clock=None):
    client, codes, audit = _base(cluster, clock or Clock())
    return Gateway(codes, Lockout(client), audit)


def api(cluster, clock=None):
    client, codes, audit = _base(cluster, clock or Clock())
    return Api(client, codes, audit)


def worker(cluster, queue, clock=None):
    client, codes, _ = _base(cluster, clock or Clock())
    return Worker(queue, codes, client)
