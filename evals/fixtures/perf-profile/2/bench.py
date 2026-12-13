#!/usr/bin/env python3
"""Replay a fixed mix of statement requests and report latency.

usage: python3 bench.py [requests]
"""
import hashlib
import json
import statistics
import sys
import time

import service


def main(requests=200):
    conn = service.connect()
    digest = hashlib.sha256()
    samples = []
    for i in range(requests):
        customer_id = 1 + (i * 37) % 1000
        started = time.perf_counter()
        body = service.customer_statement(conn, customer_id)
        samples.append((time.perf_counter() - started) * 1000)
        digest.update(json.dumps(body, sort_keys=True).encode())
    samples.sort()
    print(f"requests={requests} median={statistics.median(samples):.2f}ms "
          f"p95={samples[int(len(samples) * 0.95) - 1]:.2f}ms responses_sha={digest.hexdigest()[:16]}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 200)
