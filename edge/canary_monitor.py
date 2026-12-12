"""Estate edge canary monitor (Nemotron plan step 10; logic by Kimi Pro, capture-repaired).
Polls /__szl/health every 60s for 30 samples; appends canary_metrics_v2.jsonl;
alerts (exit 1) on any unhealthy sample or p99 > 3000ms; exit 0 with summary if all pass.
Fail-closed: request failures are recorded as unhealthy samples, never hidden."""
import urllib.request, json, time

URL = "https://szl-cosmos-holo.stephenlutar2.workers.dev/__szl/health"
OUT = "canary_metrics_v2.jsonl"
UA = "szl-canary-monitor/1.0 (estate canary; contact: stephen@szlholdings)"

def numeric(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0 else None

def poll():
    started = time.monotonic()
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": UA, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as response:
            body = json.load(response)
            http_ok = response.status == 200
        elapsed = round((time.monotonic() - started) * 1000, 3)
        space = body.get("space", {})
        gateway = body.get("gateway", {})
        space_ms = numeric(body.get("space_status_ms", space.get("status_ms", space.get("ms", elapsed))))
        gateway_ms = numeric(body.get("gateway_ms", gateway.get("ms", gateway.get("status_ms"))))
        return {
            "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "space_ok": http_ok and body.get("space_ok", space.get("ok")) is True and space_ms is not None,
            "space_status_ms": space_ms,
            "gateway_ok": body.get("gateway_ok", gateway.get("ok")) is True and gateway_ms is not None,
            "gateway_ms": gateway_ms,
        }
    except Exception:
        return {
            "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "space_ok": False,
            "space_status_ms": round((time.monotonic() - started) * 1000, 3),
            "gateway_ok": False,
            "gateway_ms": None,
        }

rows = []
with open(OUT, "a", encoding="utf-8") as out:
    for i in range(30):
        row = poll()
        rows.append(row)
        out.write(json.dumps(row, separators=(",", ":")) + "\n")
        out.flush()
        if i < 29:
            time.sleep(60)

latencies = [ms for row in rows for ms in (row["space_status_ms"], row["gateway_ms"]) if ms is not None]
ordered = sorted(latencies)
p99 = ordered[-(-99 * len(ordered) // 100) - 1] if ordered else None
error_rate = sum(not row["space_ok"] for row in rows) / len(rows)
unhealthy = any(not row["space_ok"] or not row["gateway_ok"] for row in rows)
if unhealthy or p99 is None or p99 > 3000:
    print(f"ALERT samples=30 error_rate={error_rate:.2%} p99_ms={p99} receipts={OUT}")
    raise SystemExit(1)
print(f"SUMMARY samples=30 passed=30 error_rate=0.00% p99_ms={p99:.3f} receipts={OUT}")
