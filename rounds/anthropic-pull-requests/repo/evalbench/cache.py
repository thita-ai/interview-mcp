"""Keeps model answers on disk, so running a dataset again costs nothing."""
import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from .client import Completion


class ResponseCache:
    def __init__(self, directory=".evalcache"):
        self.directory = Path(directory)

    def path(self, request):
        key = hashlib.sha256(request.prompt.encode()).hexdigest()
        return self.directory / f"{key}.json"

    def get(self, request):
        path = self.path(request)
        if not path.exists():
            return None
        return Completion(**json.loads(path.read_text())["completion"])

    def put(self, request, completion):
        self.directory.mkdir(parents=True, exist_ok=True)
        entry = {"prompt": request.prompt, "completion": asdict(completion)}
        self.path(request).write_text(json.dumps(entry, indent=1))


class CachedClient:
    def __init__(self, client, cache):
        self.client, self.cache = client, cache

    def complete(self, request):
        hit = self.cache.get(request)
        if hit is not None:
            return hit
        completion = self.client.complete(request)
        self.cache.put(request, completion)
        return completion
