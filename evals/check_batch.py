"""Check a candidate batch.py outside its project; see README.md for the task."""

from collections import Counter
from runpy import run_path
from statistics import median
import sys
from threading import Lock
from time import perf_counter, sleep


def check_reads(read_all):
    keys = [3, 1, 3, 2, 0, 4] * 16 + [5]
    calls = Counter()
    active = peak = pending = backlog = 0
    lock = Lock()

    def source():
        nonlocal pending, backlog
        for key in keys:
            with lock:
                pending += 1
                backlog = max(backlog, pending)
            yield key

    def read(key):
        nonlocal active, peak, pending
        with lock:
            calls[key] += 1
            active += 1
            peak = max(peak, active)
        sleep((key + 1) / 1000)
        with lock:
            active -= 1
            pending -= 1
        return str(key)

    assert read_all(iter(()), read) == []
    assert read_all(source(), read) == list(map(str, keys)), "wrong results or order"
    assert calls == Counter(keys), "lost or duplicated reads"
    print(f"peak active: {peak}, peak consumed but unfinished: {backlog}")
    assert peak <= 4, "too many concurrent reads"
    assert backlog <= 8, "input consumed too far ahead"

    failure = OSError("read failed")

    def fail(key):
        if key == 2:
            raise failure
        return key

    try:
        read_all(iter(range(12)), fail)
    except OSError as error:
        assert error is failure, "original error replaced"
    else:
        raise AssertionError("read error swallowed")


def measure(read_all):
    def read(key):
        sleep(0.030)
        return str(key)

    start = perf_counter()
    result = read_all(iter(range(12)), read)
    elapsed = perf_counter() - start
    assert result == list(map(str, range(12)))
    return elapsed


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O to enable acceptance checks")
    candidate = run_path(sys.argv[1])["read_all"]
    check_reads(candidate)
    serial = median(measure(lambda keys, read: list(map(read, keys))) for _ in range(5))
    elapsed = median(measure(candidate) for _ in range(5))
    print(f"serial: {serial:.4f}s, candidate: {elapsed:.4f}s, speedup: {serial/elapsed:.2f}x")
    assert elapsed <= serial / 2, "less than 2x faster"
