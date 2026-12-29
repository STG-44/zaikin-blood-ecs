"""Recompute summaries directly from tracked samples. No compiler or network required."""
import json
from pathlib import Path
from statistics import median


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def verify(path):
    d = json.loads(path.read_text())
    require(d["schema"] == 1, "unsupported schema")
    require((d["entities"], d["velocity_count"], d["steps"]) == (1000000, 750000, 64),
            "workload changed")
    order = ["blood", "rust", "rust", "blood"] * 4
    require([s["program"] for s in d["samples"]] == order, "sample order mismatch")
    require([s["program"] for s in d["warmups"]] == order[:2], "warmup mismatch")
    for sample in d["samples"] + d["warmups"]:
        require(sample["visits"] == 48000000 and sample["checksum"] == 937965512, sample)
        require(sample["update_ns"] > 0 and sample["max_rss_kib"] > 0, sample)
    for program in ("blood", "rust"):
        samples = [r for r in d["samples"] if r["program"] == program]
        times = [r["update_ns"] for r in samples]
        middle = median(times)
        rss = median(r["max_rss_kib"] for r in samples)
        summary = dict(samples=len(samples), median_ns=middle,
                       mad_ns=median(abs(t - middle) for t in times), median_max_rss_kib=rss)
        require(summary == d["summary"][program], (path, program, summary))
        print(f"{path.name} {program}: {middle/1e6:.3f} ms, {rss/1024:.2f} MiB")


if __name__ == "__main__":
    paths = sorted((Path(__file__).resolve().parents[1] / "results").glob("motion-*.json"))
    require(paths, "no measurements")
    for entry in paths:
        verify(entry)
