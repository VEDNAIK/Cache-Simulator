from __future__ import annotations
from dataclasses import dataclass, field
import time

@dataclass
class Metrics:
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    inserted: int = 0
    updated: int = 0
    bytes_in: int = 0
    bytes_out: int = 0
    total_residency_time: float = 0.0  # seconds
    residency_samples: int = 0
    created_at: float = field(default_factory=time.time)

    def record_eviction(self, inserted_at: float) -> None:
        self.evictions += 1
        self.total_residency_time += max(0.0, time.time() - inserted_at)
        self.residency_samples += 1

    @property
    def avg_residency(self) -> float:
        if self.residency_samples == 0:
            return 0.0
        return self.total_residency_time / self.residency_samples

    def to_dict(self):
        return {
            "hits": self.hits,
            "misses": self.misses,
            "evictions": self.evictions,
            "inserted": self.inserted,
            "updated": self.updated,
            "bytes_in": self.bytes_in,
            "bytes_out": self.bytes_out,
            "avg_residency": self.avg_residency,
            "created_at": self.created_at,
        }
