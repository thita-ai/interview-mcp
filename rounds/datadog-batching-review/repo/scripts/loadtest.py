"""Sends records straight to the server object and prints the rate. Run: python -m scripts.loadtest [seconds]"""
import asyncio
import json
import sys
import time

from intake import app
from intake.config import Config


async def main(seconds):
    config = Config(api_keys={"k-load": "load"}, rate_per_second=1_000_000)
    server, processor = app.build(config)
    body = json.dumps({"service": "loadtest", "message": "GET /cart 200 12ms " * 5}).encode()
    sent = refused = 0
    started = time.monotonic()
    while time.monotonic() - started < seconds:
        response = await server.handle("POST", "/v1/logs", {"x-api-key": "k-load"}, body)
        if response.status == 202:
            sent += 1
        else:
            refused += 1
    took = time.monotonic() - started
    print(f"accepted {sent} ({sent / took:.0f}/s), refused {refused}")
    processor.close()


if __name__ == "__main__":
    asyncio.run(main(float(sys.argv[1]) if len(sys.argv) > 1 else 10))
