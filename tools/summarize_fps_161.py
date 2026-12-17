"""Summarize a contiguous frame range from the 1.6.1 FABLE2_FPS_METER log."""

import argparse
import math
from pathlib import Path
import re
from statistics import fmean


def summarize(lines, first, last):
    if first < 2 or last < first:
        raise ValueError("Choose a range starting at frame 2 or later (startup excluded)")
    times = []
    for line in lines:
        match = re.fullmatch(r"mainloop rate=([0-9.]+)/s \(total (\d+)\)", line.strip())
        if not match:
            raise ValueError("Expected the per-frame 1.6.1 log, not window averages")
        rate, frame = match.groups()
        if int(frame) < first:
            continue
        if int(frame) != first + len(times) or float(rate) <= 0:
            raise ValueError("Missing or invalid frame interval")
        # Each rounded rate is the reciprocal of one interval in this release.
        times.append(1000 / float(rate))
        if int(frame) == last:
            break
    if len(times) != last - first + 1:
        raise ValueError("Incomplete frame range")
    times.sort(reverse=True)
    slow = times[:math.ceil(len(times) / 100)]
    return dict(seconds=sum(times) / 1000, fps=1000 / fmean(times),
                low1=1000 / fmean(slow), mean_ms=fmean(times),
                worst_ms=times[0], over_50ms=sum(t > 50 for t in times))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int)
    args = parser.parse_args()
    try:
        with args.log.open(encoding="utf-8") as stream:
            stats = summarize(stream, args.first, args.last)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print("Estimated guest loop:", " ".join(f"{k}={v:.2f}" for k, v in stats.items()))
