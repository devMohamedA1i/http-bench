"""CLI for cli-http-bench."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

from . import __version__
from .core import run_benchmark


def build_parser():
    p = argparse.ArgumentParser(
        prog="cli-http-bench",
        description="Async HTTP load tester with latency histograms.",
    )
    p.add_argument("url")
    p.add_argument("--requests", type=int, default=100)
    p.add_argument("--concurrency", type=int, default=10)
    p.add_argument("--method", default="GET")
    p.add_argument("--header", action="append", default=[])
    p.add_argument("--body")
    p.add_argument("--timeout", type=float, default=10.0)
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def _headers(pairs):
    out = {}
    for pair in pairs:
        if ":" not in pair:
            raise ValueError(f"header must use Name: value, got {pair}")
        key, value = pair.split(":", 1)
        out[key.strip()] = value.strip()
    return out


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        report = asyncio.run(
            run_benchmark(
                args.url,
                args.requests,
                args.concurrency,
                args.method,
                _headers(args.header),
                args.body,
                args.timeout,
            )
        )
        if args.json:
            print(json.dumps(report.to_dict(), indent=2))
        else:
            lat = report.latency_ms
            print(f"requests={report.total} ok={report.succeeded} failed={report.failed}")
            print(
                f"rps={report.requests_per_second:.2f} "
                f"p50={lat['p50']:.2f}ms p95={lat['p95']:.2f}ms p99={lat['p99']:.2f}ms"
            )
            print(f"statuses={report.status_counts}")
        return 1 if report.failed else 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
