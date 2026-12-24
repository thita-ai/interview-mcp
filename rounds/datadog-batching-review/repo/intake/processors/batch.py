"""Writes records to the store in batches, from one background thread.

The request path adds each record to a buffer. Full buffers are queued for the writer thread, which writes each
one in a single store request. See docs/batching.md.
"""
import logging
import queue
import threading
import time
import uuid

from ..store import retry
from ..store.client import MAX_REQUEST_BYTES
from ..store.errors import StoreError, StoreUnavailable
from .base import Processor

log = logging.getLogger("intake.batch")


def check_settings(config):
    if not 1 <= config.batch_max_records <= 1000:
        raise ValueError("batch_max_records must be 1 to 1000")
    if not 0 < config.batch_max_bytes <= MAX_REQUEST_BYTES:
        raise ValueError("batch_max_bytes must fit in one store request")
    if config.batch_max_wait <= 0:
        raise ValueError("batch_max_wait must be positive")
    if config.batch_queue_size < 1:
        raise ValueError("batch_queue_size must be at least 1")


class BatchProcessor(Processor):
    def __init__(self, store, metrics, config, clock, sleep=time.sleep):
        check_settings(config)
        self.store = store
        self.metrics = metrics
        self.config = config
        self.clock = clock
        self.sleep = sleep
        self._buffer = []
        self._buffer_bytes = 0
        self._oldest = None                  # when the first record in the buffer arrived
        self._lock = threading.Lock()
        self._batches = queue.Queue(maxsize=config.batch_queue_size)
        self._stopping = threading.Event()
        self._writer = threading.Thread(target=self._run, name="batch-writer", daemon=True)
        self._writer.start()

    # ---- the request path

    def submit(self, record):
        size = len(record.message)
        ready = []
        with self._lock:
            if self._buffer and self._buffer_bytes + size > self.config.batch_max_bytes:
                ready.append(self._take())
            if not self._buffer:
                self._oldest = self.clock.now()
            self._buffer.append(record)
            self._buffer_bytes += size
            full = len(self._buffer) >= self.config.batch_max_records
            old = self.clock.now() - self._oldest >= self.config.batch_max_wait
            if full or old:
                ready.append(self._take())
        for batch in ready:
            self._hand_over(batch)

    def _take(self):
        """The buffered records, leaving the buffer empty. The caller holds the lock."""
        batch, self._buffer = self._buffer, []
        self._buffer_bytes = 0
        self._oldest = None
        return batch

    def _hand_over(self, batch):
        """Queue a batch for the writer."""
        self._batches.put(batch)
        self.metrics.gauge("intake_batch_queue_depth", self._batches.qsize())

    # ---- the writer thread

    def _run(self):
        while not self._stopping.is_set():
            try:
                batch = self._batches.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                self._send(batch)
            except Exception:
                log.exception("the writer failed on a batch")
            finally:
                self._batches.task_done()

    def _send(self, batch):
        batch_id = uuid.uuid4().hex[:12]
        started = self.clock.now()
        for record in batch:
            self.metrics.incr("intake_records_stored_total", tenant=record.tenant)

        def write():
            if self.store.write(batch).rejected:
                raise StoreUnavailable("the store turned records away")

        try:
            retry.call(write, self.config.store_attempts, self.config.retry_base_delay, (StoreUnavailable,), sleep=self.sleep)
        except StoreError as err:
            log.error("could not write batch %s of %d records: %s", batch_id, len(batch), err)
        self.metrics.gauge("intake_batch_write_seconds", self.clock.now() - started, batch=batch_id)

    # ---- shutdown

    def flush(self):
        """Queue whatever is buffered and wait until the writer has dealt with everything queued."""
        with self._lock:
            batch = self._take()
        if batch:
            self._hand_over(batch)
        self._batches.join()

    def close(self):
        """Stop the writer."""
        self._stopping.set()
        self._writer.join(timeout=5)
