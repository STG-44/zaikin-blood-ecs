"""Paired release measurements. Run from the repository root on Linux x86-64-v3."""

import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
from tempfile import TemporaryDirectory

N = 1_000_000
STEPS = 64
ROUNDS = 8


def expected():
    # Closed form in integers, independent of either floating-point update loop.
    total = 0
    for i in range(N):
        total += i % 251 + 3 * (i % 193) + 7 * (i % 151)
        if i % 4:
            total += 16 * (i % 7 - 3 + 3 * (i % 5 - 2) + 7 * (i % 3 - 1))
    return total


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def run(name, checksum):
    with TemporaryDirectory() as tmp:
        report = Path(tmp) / "rss"
        raw = output("/usr/bin/time", "-f", "%M", "-o", str(report), f"./bin/{name}")
        elapsed, visits, value = map(int, raw.split())
        rss = int(report.read_text())
    if visits != STEPS * N * 3 // 4 or value != checksum or elapsed <= 0 or rss <= 0:
        raise ValueError((name, raw, rss, checksum))
    return dict(program=name, update_ns=elapsed, max_rss_kib=rss, visits=visits, checksum=value)


def summarize(samples, name):
    group = [s for s in samples if s["program"] == name]
    ns = [s["update_ns"] for s in group]
    median = statistics.median(ns)
    return dict(samples=len(group), median_ns=median,
                mad_ns=statistics.median(abs(t - median) for t in ns),
                median_max_rss_kib=statistics.median(s["max_rss_kib"] for s in group))


def main():
    if os.environ.get("BLOOD_CPU") != "x86-64-v3":
        raise RuntimeError("Set BLOOD_CPU=x86-64-v3 to match Rust")
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    host = dict(cpu=cpu, platform=platform.platform(), os=platform.freedesktop_os_release()["PRETTY_NAME"],
                blood=output("blood", "--version"), rust=output("rustc", "+1.91.1", "--version"),
                clang=output("clang", "--version").splitlines()[0], revision=output("git", "rev-parse", "HEAD"))
    commands = {
        "blood": ["blood", "build", "--release", "motion.main", "-o", "./bin/blood"],
        "rust": ["rustc", "+1.91.1", "--edition=2021", "-C", "target-cpu=x86-64-v3",
                 "-C", "opt-level=3", "-C", "overflow-checks=yes", "bench/reference.rs", "-o", "./bin/rust"],
    }
    Path("bin").mkdir(exist_ok=True)
    for command in commands.values():
        subprocess.run(command, check=True)
    checksum = expected()
    warmups = [run(name, checksum) for name in commands]
    samples = []
    for i in range(ROUNDS):
        for name in (list(commands) if i % 2 == 0 else list(reversed(commands))):
            samples.append(run(name, checksum))
    summary = {name: summarize(samples, name) for name in commands}
    result = dict(schema=1, host=host, commands=commands, entities=N, steps=STEPS,
                  velocity_count=N * 3 // 4, warmups=warmups, samples=samples, summary=summary)
    Path("bin/measurement.json").write_text(json.dumps(result, indent=2) + "\n")
    for key, value in result.items():
        print("ECS", key, json.dumps(value, separators=(",", ":")))


if __name__ == "__main__":
    main()
