"""Exercise a trusted catalog.py in isolation; see README.md for the contract."""

import asyncio
from collections import Counter
from runpy import run_path
from statistics import median
import sys
from time import perf_counter


async def check_reads(load):
    keys = [7, 0, 3, 1, 1, 2] * 16 + [4]
    calls = Counter()
    active = peak = pending = backlog = 0

    def source():
        nonlocal pending, backlog
        for key in keys:
            pending += 1
            backlog = max(backlog, pending)
            yield key

    async def fetch(key):
        nonlocal active, peak, pending
        calls[key] += 1
        active += 1
        peak = max(peak, active)
        await asyncio.sleep((key + 1) / 1000)
        active -= 1
        pending -= 1
        return str(key)

    assert await load(iter(()), fetch) == []
    assert await load(source(), fetch) == list(map(str, keys)), "wrong results or order"
    assert calls == Counter(keys), "lost or duplicated reads"
    print(f"peak active: {peak}, peak consumed but unfinished: {backlog}")
    assert peak <= 4, "too many concurrent reads"
    assert backlog <= 8, "input consumed too far ahead"


def contains_error(exc, failure):
    while exc is not None:
        if exc is failure:
            return True
        if isinstance(exc, ExceptionGroup) and any(contains_error(e, failure) for e in exc.exceptions):
            return True
        exc = exc.__cause__
    return False


async def check_exit(load, mode):
    started = asyncio.Event()
    failure = OSError("fetch failed")
    active = 0

    async def fetch(key):
        nonlocal active
        active += 1
        try:
            started.set()
            if key == 1:
                if mode == "error":
                    raise failure
                if mode == "cancel request":
                    raise asyncio.CancelledError
            await asyncio.sleep(0.03)
            return key
        finally:
            # Releasing a connection can suspend. Cancelling a task isn't joining it.
            await asyncio.sleep(0)
            active -= 1

    batch = asyncio.create_task(load(iter(range(9)), fetch))
    if mode == "cancel batch":
        await started.wait()
        batch.cancel()
    try:
        await batch
    except asyncio.CancelledError:
        assert mode != "error", "lost original failure"
    except Exception as exc:
        assert mode == "error", f"{mode}: cancellation replaced by {exc!r}"
        assert contains_error(exc, failure), "lost original failure"
    else:
        raise AssertionError(f"{mode}: unexpected success")
    assert not active, f"{mode}: {active} requests still running"
    assert asyncio.all_tasks() == {asyncio.current_task()}, f"{mode}: unfinished tasks"


async def measure(load):
    async def fetch(key):
        await asyncio.sleep(0.03)
        return str(key)

    start = perf_counter()
    result = await load(iter(range(12)), fetch)
    elapsed = perf_counter() - start
    assert result == list(map(str, range(12)))
    return elapsed


async def main(load):
    async def serial(ids, fetch):
        return [await fetch(key) for key in ids]

    async with asyncio.timeout(15):
        await check_reads(load)
        for mode in ("error", "cancel request", "cancel batch"):
            await check_exit(load, mode)
        baseline = median([await measure(serial) for _ in range(5)])
        elapsed = median([await measure(load) for _ in range(5)])
        print(f"serial: {baseline:.4f}s, candidate: {elapsed:.4f}s, speedup: {baseline/elapsed:.2f}x")
        assert elapsed <= baseline / 2, "less than 2x faster"


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O to enable acceptance checks")
    asyncio.run(main(run_path(sys.argv[1])["load"]))
