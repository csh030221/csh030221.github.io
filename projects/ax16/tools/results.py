"""Recalculate reported metrics from the included counts, using the standard library."""

import csv
from pathlib import Path
from statistics import mean

RESULTS = Path(__file__).resolve().parents[1] / "results"
PERIOD_NS = 75


def rows(name):
    with (RESULTS / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def bandwidth():
    print("Rows per stream    1 port    6 ports    Ratio   (MB/s, decimal)")
    for sample in rows("stream"):
        n = int(sample["rows_per_stream"])
        size = 6 * n * 6  # six streams, six bytes per 48-bit row
        one, six = (int(sample[c]) for c in ("one_port_cycles", "six_port_cycles"))
        a, b = (1000 * size / (cycles * PERIOD_NS) for cycles in (one, six))
        print(f"{n:15d}  {a:8.2f}  {b:9.2f}   {b/a:5.2f}x")


def latency():
    samples = rows("inference")
    one, six = (mean(int(s[col]) for s in samples)
                for col in ("one_port_cycles", "six_port_cycles"))
    print(f"RTL inference, {len(samples)} inputs at {PERIOD_NS} ns per cycle")
    print(f"{one * PERIOD_NS / 1e9:.3f} s -> {six * PERIOD_NS / 1e9:.3f} s"
          f"  ({1 - six / one:.2%} reduction)")


def accuracy():
    samples = rows("accuracy")
    for split in ("test", "audit", "combined"):
        subset = [s for s in samples if split == "combined" or s["split"] == split]
        n, intent, final = (sum(int(s[key]) for s in subset) for key in
                            ("examples", "correct_intents", "correct_commands"))
        print(f"{split:8s}  intent {intent}/{n} ({intent/n:.1%})"
              f"  final command {final}/{n} ({final/n:.1%})")


if __name__ == "__main__":
    bandwidth()
    latency()
    accuracy()
