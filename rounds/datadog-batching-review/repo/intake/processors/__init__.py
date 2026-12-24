import logging

from .batch import BatchProcessor
from .sync import SyncProcessor

log = logging.getLogger("intake.processors")


def build(config, store, metrics, clock):
    """The processor the settings ask for. INTAKE_BATCHING=0 goes back to one write per record."""
    if not config.batching:
        log.info("writing records one at a time")
        return SyncProcessor(store, metrics, config)
    try:
        processor = BatchProcessor(store, metrics, config, clock)
    except ValueError as err:
        log.error("batch settings are not usable: %s", err)
        return None
    log.info("writing records in batches of up to %d", config.batch_max_records)
    return processor
