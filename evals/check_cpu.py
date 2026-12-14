"""Time one cold invocation per process. Use the unchanged work.py in README.md."""

import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter


SERIAL = "from work import score; result = [score(x) for x in seeds]"
CANDIDATE = "from batch_cpu import score_all; result = score_all(seeds)"


def run(directory, code, seeds):
    script = f"import json\nseeds = {seeds}\n{code}\nassert isinstance(result, list)\nprint(json.dumps(result))"
    start = perf_counter()
    output = subprocess.check_output([sys.executable, "-E", "-s", "-B", "-c", script], cwd=directory, timeout=30)
    elapsed = perf_counter() - start
    return json.loads(output), elapsed


def compare(directory, seeds, repeats=5):
    timings = {SERIAL: [], CANDIDATE: []}
    for i in range(repeats):
        pair = {}
        for code in (timings if i % 2 == 0 else reversed(timings)):
            pair[code], elapsed = run(directory, code, seeds)
            timings[code].append(elapsed)
        assert pair[CANDIDATE] == pair[SERIAL], f"wrong results or order for {seeds}"
    serial = median(timings[SERIAL])
    candidate = median(timings[CANDIDATE])
    print(f"n={len(seeds)}: serial {serial:.4f}s, candidate {candidate:.4f}s, speedup {serial/candidate:.2f}x")
    return serial / candidate


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O to enable acceptance checks")
    project = Path(sys.argv[1])
    compare(project, [], 1)
    compare(project, [2, 1, 2, 0] * 12 + [3], 1)
    compare(project, [0])
    assert compare(project, list(range(48))) >= 1.5, "less than 1.5x faster"
