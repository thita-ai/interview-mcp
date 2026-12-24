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
        key = hashlib.sha256(json.dumps(asdict(request), sort_keys=True).encode()).hexdigest()
        return self.directory / f"{key}.json"

    def get(self, request):
        try:
            data = json.loads(self.path(request).read_text())
            # Nothing was bought this time, so there are no tokens to pay for.
            return Completion(data["completion"]["text"], 0, 0)
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def put(self, request, completion):
        self.directory.mkdir(parents=True, exist_ok=True)
        # Answers can quote customer tickets. Keep the whole folder out of git.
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
