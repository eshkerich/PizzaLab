"""Small reproducible async load/stress runner using HTTPX.

Usage: python scripts/load_test.py --base-url http://127.0.0.1:8000
The runner is intentionally dependency-light and produces JSON + PNG artifacts.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STAGES = [
    {"name": "baseline", "users": 1, "iterations": 20},
    {"name": "target", "users": 10, "iterations": 12},
    {"name": "load", "users": 25, "iterations": 8},
    {"name": "stress_1", "users": 50, "iterations": 6},
    {"name": "stress_2", "users": 100, "iterations": 5},
    {"name": "stress_3", "users": 150, "iterations": 4},
]
ROUTES = ["/api/health", "/api/pizzas", "/api/pizzas/1"]


def percentile(values: list[float], value: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[max(0, min(len(ordered) - 1, math.ceil(value * len(ordered)) - 1))]


async def run_stage(client: httpx.AsyncClient, stage: dict, think_time: float) -> dict:
    timings: list[float] = []
    failures: list[str] = []
    statuses: dict[str, int] = {}
    start = time.perf_counter()

    async def virtual_user(user_number: int) -> None:
        for iteration in range(stage["iterations"]):
            for route in ROUTES:
                request_started = time.perf_counter()
                try:
                    response = await client.get(route)
                    duration = (time.perf_counter() - request_started) * 1000
                    timings.append(duration)
                    statuses[str(response.status_code)] = statuses.get(str(response.status_code), 0) + 1
                    if response.status_code != 200:
                        failures.append(f"VU{user_number} {route}: HTTP {response.status_code}")
                except httpx.HTTPError as error:
                    timings.append((time.perf_counter() - request_started) * 1000)
                    failures.append(f"VU{user_number} {route}: {type(error).__name__}")
            if think_time:
                await asyncio.sleep(think_time)

    await asyncio.gather(*(virtual_user(i + 1) for i in range(stage["users"])))
    elapsed = time.perf_counter() - start
    request_count = len(timings)
    errors = len(failures)
    return {
        "name": stage["name"],
        "users": stage["users"],
        "iterations_per_user": stage["iterations"],
        "requests": request_count,
        "duration_seconds": round(elapsed, 3),
        "throughput_rps": round(request_count / elapsed, 2) if elapsed else 0,
        "mean_ms": round(statistics.fmean(timings), 2) if timings else 0,
        "median_ms": round(statistics.median(timings), 2) if timings else 0,
        "p95_ms": round(percentile(timings, 0.95), 2),
        "max_ms": round(max(timings), 2) if timings else 0,
        "error_count": errors,
        "error_rate_pct": round(errors / request_count * 100, 3) if request_count else 0,
        "http_statuses": statuses,
        "sample_errors": failures[:10],
    }


async def main_async(args: argparse.Namespace) -> list[dict]:
    stages = DEFAULT_STAGES if not args.quick else [
        {"name": "baseline", "users": 1, "iterations": 5},
        {"name": "target", "users": 5, "iterations": 4},
        {"name": "stress", "users": 15, "iterations": 3},
    ]
    timeout = httpx.Timeout(args.timeout)
    limits = httpx.Limits(max_connections=max(200, max(stage["users"] for stage in stages) * 4), max_keepalive_connections=100)
    async with httpx.AsyncClient(base_url=args.base_url, timeout=timeout, limits=limits) as client:
        health = await client.get("/api/health")
        health.raise_for_status()
        results = []
        for stage in stages:
            result = await run_stage(client, stage, args.think_time)
            results.append(result)
            print(f"{result['name']:10s} users={result['users']:>3} req={result['requests']:>5} "
                  f"RPS={result['throughput_rps']:>7} p95={result['p95_ms']:>7}ms "
                  f"errors={result['error_rate_pct']:.2f}%")
    return results


def write_artifacts(results: list[dict], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    baseline = results[0]["p95_ms"] if results else 0
    degradation = None
    for result in results[1:]:
        if result["p95_ms"] > max(baseline * 2, 500) or result["error_rate_pct"] > 1:
            degradation = result["users"]
            break
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "tool": "HTTPX async load runner",
        "target": "PizzaLab FastAPI / SQLite local test instance",
        "profile": {"actions": ROUTES, "think_time_seconds": 0.02, "metric": "p95 response time, RPS, error rate"},
        "degradation_threshold": "p95 > max(2 × baseline p95, 500 ms) or error rate > 1%",
        "degradation_users": degradation,
        "stages": results,
    }
    (output_dir / "load-results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    users = [item["users"] for item in results]
    p95 = [item["p95_ms"] for item in results]
    mean = [item["mean_ms"] for item in results]
    fig, axis = plt.subplots(figsize=(9, 5.2))
    axis.plot(users, p95, marker="o", linewidth=2, label="p95")
    axis.plot(users, mean, marker="s", linewidth=1.5, label="Среднее")
    axis.set_title("PizzaLab: время ответа при росте параллельных пользователей")
    axis.set_xlabel("Одновременные виртуальные пользователи")
    axis.set_ylabel("Время ответа, мс")
    axis.grid(True, alpha=0.3)
    axis.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "load-response.png", dpi=160)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--think-time", type=float, default=0.02)
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--quick", action="store_true", help="small smoke profile")
    args = parser.parse_args()
    results = asyncio.run(main_async(args))
    write_artifacts(results, ROOT / "docs" / "reports")


if __name__ == "__main__":
    main()
