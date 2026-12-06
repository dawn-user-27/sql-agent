"""Load-test harness: fire parallel saves of one conversation and report the results.

Prepared before recording. Each candidate is a function save(store, user_id, conv_id, messages)
that may raise Conflict when it refuses a stale write.
"""
import time, uuid
from concurrent.futures import ThreadPoolExecutor


class Conflict(Exception):
    pass


def run(name, save, store, user_id, rounds, writers=8):
    errors = conflicts = lost = 0
    latencies = []

    def one(conv, i):
        start = time.perf_counter()
        try:
            save(store, user_id, conv, [{"device": i}])
            result = "ok"
        except Conflict:
            result = "conflict"
        except Exception:
            result = "error"
        latencies.append((time.perf_counter() - start) * 1000)
        return result

    with ThreadPoolExecutor(writers) as pool:
        for _ in range(rounds):
            conv = uuid.uuid4().hex
            store._run("INSERT INTO conversations (user_id, id, title, messages, updated_at) "
                       "VALUES (?, ?, 't', '[]', ?)", (user_id, conv, time.time()))
            results = list(pool.map(lambda i: one(conv, i), range(writers)))
            errors += results.count("error")
            conflicts += results.count("conflict")
            lost += max(results.count("ok") - 1, 0)   # successful writes overwritten by another
    latencies.sort()
    print(f"{name:10} errors={errors:4} lost={lost:4} conflicts={conflicts:4} "
          f"p95={latencies[int(len(latencies) * .95)]:.1f}ms")
