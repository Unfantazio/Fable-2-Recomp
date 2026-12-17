from pathlib import Path
import runpy

import pytest

script = Path(__file__).resolve().parents[2] / "tools/summarize_fps_161.py"
summarize = runpy.run_path(str(script))["summarize"]


def test_interval_weighting_and_inclusive_range():
    lines = [f"mainloop rate={rate}/s (total {i})" for i, rate in
             enumerate([0, 100, 25, 10, 5], 1)]
    stats = summarize(lines, 2, 4)
    assert stats == pytest.approx(dict(seconds=0.15, fps=20, low1=10,
                                       mean_ms=50, worst_ms=100, over_50ms=1))


@pytest.mark.parametrize("lines", [
    [], ["mainloop rate=30/s (total 3)"], ["mainloop rate=0/s (total 2)"],
    ["mainloop rate=60.0/s low1%=50.0 worst=20ms"],
])
def test_reject_invalid_samples(lines):
    with pytest.raises(ValueError):
        summarize(lines, 2, 2)
