"""Keeps model answers on disk, so running a dataset again costs nothing."""
import hashlib
import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

from .client import Completion


class ResponseCache:
    def __init__(self, directory=".evalcache"):
        self.directory = Path(directory)

    def path(self, request):
        key = hashlib.sha256((request.model + request.prompt).encode()).hexdigest()
        return self.directory / f"{key}.json"

    def get(self, request):
        path = self.path(request)
        if not path.exists():
            return None
        data = json.loads(path.read_text())
        return Completion(data["completion"]["text"], 0, 0)

    def put(self, request, completion):
        self.directory.mkdir(parents=True, exist_ok=True)
        (self.directory / ".gitignore").write_text("*\n")
        with tempfile.NamedTemporaryFile("w", dir=self.directory, delete=False) as f:
            json.dump({"completion": asdict(completion)}, f)
        os.replace(f.name, self.path(request))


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
