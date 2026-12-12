# cli-http-bench

Async HTTP load tester outputting p50/p95/p99 latency histograms, RPS, and status-code breakdowns.

Built in Python for developer CLI workflows and media automation—fast, scriptable, and offline-testable.

## Problem

Average latency hides tail behaviour. This benchmark reports percentiles and a histogram over real concurrent requests so capacity decisions use the distribution, not a single mean.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Benchmark an endpoint:

```bash
cli-http-bench https://api.example.com/health --requests 200 --concurrency 20
```

3. Emit JSON for CI:

```bash
cli-http-bench https://api.example.com/health --requests 100 --json > bench.json
```

## Architecture

Requests run behind an asyncio semaphore. Successful latencies feed percentile and histogram calculations; HTTP and transport failures are counted separately with status breakdowns. The transport is injectable for offline tests.

## Usage

```python
import asyncio
from cli_http_bench import run_benchmark

report = asyncio.run(run_benchmark("https://api.example.com/health", total_requests=100))
print(report.latency_ms)
```

CLI flags: positional `url`, `--requests`, `--concurrency`, `--method`, repeated `--header`, `--body`, `--timeout`, and `--json`.

## License

Apache-2.0. See [LICENSE](LICENSE).
