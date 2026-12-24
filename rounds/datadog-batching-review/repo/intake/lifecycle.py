"""Stopping without losing anything. The deploy sends SIGTERM and kills the process 30 seconds later."""
import asyncio
import logging
import signal

log = logging.getLogger("intake.lifecycle")


def stop_requested():
    """An event that is set when the deploy asks us to stop."""
    event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(signum, event.set)
    return event


async def shutdown(server, processor):
    log.info("shutting down")
    server.stop_accepting()
    await server.wait_idle()
    processor.close()
    log.info("done")
