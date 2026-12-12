"""Async HTTP load testing with percentile histograms."""

from __future__ import annotations

import asyncio
import math
import time
from collections import Counter
from dataclasses import dataclass

import httpx

BUCKETS_MS = [1, 5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000]


def percentile(values, pct):
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    rank = (pct / 100) * (len(ordered) - 1)
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return float(ordered[int(rank)])
    return float(ordered[low] + (ordered[high] - ordered[low]) * (rank - low))


def histogram(values):
    counts = []
    previous = 0
    total = len(values)
    for upper in BUCKETS_MS:
        count = sum(1 for v in values if previous < v <= upper)
        counts.append(
            {"upper_ms": upper, "count": count, "pct": (count / total * 100 if total else 0.0)}
        )
        previous = upper
    overflow = sum(1 for v in values if v > BUCKETS_MS[-1])
    counts.append(
        {"upper_ms": None, "count": overflow, "pct": (overflow / total * 100 if total else 0.0)}
    )
    return counts


@dataclass(frozen=True, slots=True)
class BenchReport:
    url: str
    total: int
    succeeded: int
    failed: int
    duration_s: float
    requests_per_second: float
    latency_ms: dict
    status_counts: dict
    histogram: list

    def to_dict(self):
        return {
            "url": self.url,
            "total": self.total,
            "succeeded": self.succeeded,
            "failed": self.failed,
            "duration_s": self.duration_s,
            "requests_per_second": self.requests_per_second,
            "latency_ms": self.latency_ms,
            "status_counts": self.status_counts,
            "histogram": self.histogram,
        }


async def run_benchmark(
    url,
    total_requests=100,
    concurrency=10,
    method="GET",
    headers=None,
    body=None,
    timeout=10.0,
    transport=None,
):
    if total_requests < 1 or concurrency < 1:
        raise ValueError("total_requests and concurrency must be positive")
    semaphore = asyncio.Semaphore(concurrency)
    latencies = []
    statuses = Counter()
    errors = 0
    started = time.perf_counter()

    async with httpx.AsyncClient(
        transport=transport, timeout=timeout, headers=headers or {}
    ) as client:

        async def one():
            nonlocal errors
            async with semaphore:
                req_started = time.perf_counter()
                try:
                    response = await client.request(method, url, content=body)
                    elapsed = (time.perf_counter() - req_started) * 1000
                    statuses[str(response.status_code)] += 1
                    if response.status_code < 400:
                        latencies.append(elapsed)
                    else:
                        errors += 1
                except httpx.HTTPError:
                    errors += 1
                    statuses["error"] += 1

        await asyncio.gather(*(one() for _ in range(int(total_requests))))

    duration = time.perf_counter() - started
    succeeded = len(latencies)
    return BenchReport(
        url=url,
        total=int(total_requests),
        succeeded=succeeded,
        failed=int(total_requests) - succeeded,
        duration_s=duration,
        requests_per_second=(succeeded / duration if duration else 0.0),
        latency_ms={
            "p50": percentile(latencies, 50),
            "p95": percentile(latencies, 95),
            "p99": percentile(latencies, 99),
            "mean": (sum(latencies) / len(latencies) if latencies else 0.0),
        },
        status_counts=dict(sorted(statuses.items())),
        histogram=histogram(latencies),
    )
