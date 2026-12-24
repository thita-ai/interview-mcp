"""Settings, read once at start from the environment."""
import os
from dataclasses import dataclass, field


@dataclass
class Config:
    port: int = 8080
    max_body_bytes: int = 64 * 1024
    max_message_bytes: int = 32 * 1024
    rate_per_second: int = 2000             # per API key
    store_attempts: int = 4
    retry_base_delay: float = 0.1           # seconds; doubles after each attempt
    api_keys: dict = field(default_factory=dict)     # key -> tenant
    batching: bool = True
    batch_max_records: int = 40
    batch_max_bytes: int = 1_000_000
    batch_max_wait: float = 2.0             # seconds
    batch_queue_size: int = 250             # full batches waiting for the writer

    @classmethod
    def from_env(cls, env=None):
        env = os.environ if env is None else env
        keys = dict(pair.split(":", 1) for pair in env.get("INTAKE_API_KEYS", "").split(",") if pair)
        return cls(
            port=int(env.get("INTAKE_PORT", 8080)),
            rate_per_second=int(env.get("INTAKE_RATE_PER_SECOND", 2000)),
            store_attempts=int(env.get("INTAKE_STORE_ATTEMPTS", 4)),
            api_keys=keys,
            batching=env.get("INTAKE_BATCHING", "1") != "0",
            batch_max_records=int(env.get("INTAKE_BATCH_MAX_RECORDS", 40)),
            batch_max_bytes=int(env.get("INTAKE_BATCH_MAX_BYTES", 1_000_000)),
            batch_max_wait=float(env.get("INTAKE_BATCH_MAX_WAIT", 2.0)),
            batch_queue_size=int(env.get("INTAKE_BATCH_QUEUE_SIZE", 250)),
        )
