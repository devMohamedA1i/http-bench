import asyncio

import httpx
import pytest

from cli_http_bench import histogram, percentile, run_benchmark
from cli_http_bench.cli import build_parser


def test_percentile():
    assert percentile([1, 2, 3, 4], 50) == 2.5
    assert percentile([], 95) == 0.0


def test_histogram():
    hist = histogram([0.5, 2, 6000])
    assert hist[0]["count"] == 1
    assert hist[-1]["count"] == 1


def test_run_benchmark_mock():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] == 3:
            return httpx.Response(500)
        return httpx.Response(200, text="ok")

    report = asyncio.run(
        run_benchmark(
            "https://api.test/items",
            total_requests=5,
            concurrency=2,
            transport=httpx.MockTransport(handler),
        )
    )
    assert report.total == 5
    assert report.succeeded == 4
    assert report.failed == 1
    assert report.status_counts == {"200": 4, "500": 1}
    assert report.requests_per_second > 0


def test_benchmark_validation():
    with pytest.raises(ValueError):
        asyncio.run(run_benchmark("https://x.test", total_requests=0))


def test_cli_defaults():
    args = build_parser().parse_args(["https://example.com"])
    assert args.requests == 100
    assert args.concurrency == 10
