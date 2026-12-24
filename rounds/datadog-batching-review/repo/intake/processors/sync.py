"""Writes each record as it arrives."""
from ..store.errors import StoreUnavailable
from ..store import retry
from .base import Overloaded, Processor


class SyncProcessor(Processor):
    def __init__(self, store, metrics, config):
        self.store = store
        self.metrics = metrics
        self.config = config

    def submit(self, record):
        def write():
            if self.store.write([record]).rejected:
                raise StoreUnavailable("the store turned the record away")

        try:
            retry.call(write, self.config.store_attempts, self.config.retry_base_delay, (StoreUnavailable,))
        except StoreUnavailable as err:
            raise Overloaded(str(err))
        self.metrics.incr("intake_records_stored_total", tenant=record.tenant)
