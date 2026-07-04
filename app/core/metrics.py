import time
from typing import Dict, Any, Optional
from dataclasses import dataclass
from collections import defaultdict
import asyncio
from loguru import logger

@dataclass
class MetricEntry:
    count: int = 0
    total_time: float = 0.0
    errors: int = 0
    last_called: float = 0.0

class MetricsCollector:
    """Simple in-memory metrics collector."""
    
    def __init__(self):
        self._metrics: Dict[str, MetricEntry] = defaultdict(MetricEntry)
        self._lock = asyncio.Lock()
    
    async def record(self, name: str, duration: float, error: bool = False) -> None:
        async with self._lock:
            entry = self._metrics[name]
            entry.count += 1
            entry.total_time += duration
            entry.last_called = time.time()
            if error:
                entry.errors += 1
    
    async def get_metrics(self) -> Dict[str, Any]:
        async with self._lock:
            result = {}
            for name, entry in self._metrics.items():
                avg_time = entry.total_time / entry.count if entry.count > 0 else 0
                result[name] = {
                    'count': entry.count,
                    'avg_duration_ms': round(avg_time * 1000, 2),
                    'total_duration_s': round(entry.total_time, 3),
                    'errors': entry.errors,
                    'error_rate': round(entry.errors / entry.count, 4) if entry.count > 0 else 0,
                    'last_called': entry.last_called,
                }
            return result
    
    async def reset(self) -> None:
        async with self._lock:
            self._metrics.clear()


_metrics_instance: Optional[MetricsCollector] = None

def get_metrics() -> MetricsCollector:
    global _metrics_instance
    if _metrics_instance is None:
        _metrics_instance = MetricsCollector()
    return _metrics_instance
