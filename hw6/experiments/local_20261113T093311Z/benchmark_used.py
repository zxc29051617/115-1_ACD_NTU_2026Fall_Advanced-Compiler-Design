#!/usr/bin/env python3
"""Run paired baseline/MERIT measurements on the current host (Linux/ws1)."""

import argparse
import datetime
import hashlib
import json
import math
from pathlib import Path
import platform
import random
import re
import statistics
import subprocess
import time


HERE = Path(__file__).resolve().parent
MAX_REPEATS = 10000000


def run(command):
    start = time.perf_counter()
    result = subprocess.run([str(arg) for arg in command], text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    elapsed = time.perf_counter() - start
    if result.returncode:
        raise RuntimeError("Command failed: " + " ".join(map(str, command))
                           + "\n" + result.stdout + result.stderr)
    return result.stdout, elapsed


def bootstrap_interval(ratios, seed=6):
    """Percentile bootstrap interval for the median of paired runtime ratios."""
    rng = random.Random(seed)
    medians = sorted(statistics.median(rng.choices(ratios, k=len(ratios)))
                     for _ in range(10000))
    return [medians[249], medians[9749]]


def measure_pair(executables, case, distribution, length, repeats, rng):
    order = ["baseline", "merit"]
    rng.shuffle(order)
    pair = {"execution_order": order, "repeats": repeats}
    for variant in order:
        stdout, _ = run([executables[variant], case, distribution, length, repeats])
        measurement = json.loads(stdout)
        seconds = measurement["seconds"]
        if not math.isfinite(seconds) or seconds <= 0:
            raise RuntimeError("Invalid runtime measurement")
        pair[variant] = measurement
    if pair["baseline"]["checksum"] != pair["merit"]["checksum"]:
        raise RuntimeError("Baseline and MERIT checksums differ")
    pair["speedup"] = pair["baseline"]["seconds"] / pair["merit"]["seconds"]
    return pair


def calibrate(executables, case, distribution, args, rng):
    repeats = args.repeats
    records = []
    target_met = args.min_seconds == 0
    if not target_met:
        for attempt in range(3):
            pair = measure_pair(executables, case, distribution, args.length, repeats, rng)
            records.append(pair)
            fastest = min(pair["baseline"]["seconds"], pair["merit"]["seconds"])
            target_met = fastest >= args.min_seconds
            if target_met or repeats == MAX_REPEATS or attempt == 2:
                break
            estimate = min(MAX_REPEATS, repeats * (args.min_seconds / fastest) * 1.25)
            repeats = min(MAX_REPEATS, max(repeats + 1, math.ceil(estimate)))
    return {"chosen_repeats": repeats, "minimum_seconds": args.min_seconds,
            "target_met": target_met, "raw_pairs": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--opt", default="opt")
    parser.add_argument("--clang", default="clang")
    parser.add_argument("--plugin", required=True, type=Path)
    parser.add_argument("--out", type=Path,
                        help="New output directory; defaults to a timestamped directory")
    parser.add_argument("--case", choices=("simple", "reverse", "all"), default="all")
    parser.add_argument("--pipeline", choices=("standalone", "o2", "all"), default="all",
                        help="Measure the isolated pass, its addition to full O2, or both")
    parser.add_argument("--trials", type=int, default=11)
    parser.add_argument("--length", type=int, default=65536)
    parser.add_argument("--repeats", type=int, default=500)
    parser.add_argument("--min-seconds", type=float, default=0.2,
                        help="Calibration target for both variants; 0 keeps the requested repeats")
    args = parser.parse_args()
    if args.trials < 5 or args.length <= 0 or not 0 < args.repeats <= MAX_REPEATS:
        parser.error("Use at least five trials, positive length, and repeats from 1 to 10000000")
    if not math.isfinite(args.min_seconds) or args.min_seconds < 0:
        parser.error("Minimum seconds must be finite and nonnegative")
    started = datetime.datetime.now(datetime.timezone.utc)
    if args.out is None:
        args.out = HERE.parent / "out" / "benchmark" / started.strftime("%Y%m%dT%H%M%S%fZ")
    args.out.mkdir(parents=True, exist_ok=True)
    report_path = args.out / "results.json"
    if report_path.exists():
        parser.error("Output already contains results.json; choose a new --out directory")
    plugin = args.plugin.resolve()
    result = {
        "status": "running",
        "timestamp_utc": started.isoformat(),
        "hostname": platform.node(), "platform": platform.platform(),
        "processor": platform.processor(),
        "ws1_status": "Verify the recorded hostname against your ws1 login host",
        "settings": {"trials": args.trials, "length": args.length,
                     "initial_repeats": args.repeats, "min_seconds": args.min_seconds,
                     "max_calibration_rounds": 3, "max_repeats": MAX_REPEATS,
                     "case": args.case, "pipeline": args.pipeline},
        "timing_scope": "C CLOCK_MONOTONIC around repeated calls to the hot-loop kernel",
        "codegen": "clang -O2 -Xclang -disable-llvm-passes",
        "input_seed": "0x123456789abcdef",
        "cases": {},
    }
    report_path.write_text(json.dumps(result, indent=2) + "\n")
    try:
        result["plugin_sha256"] = hashlib.sha256(plugin.read_bytes()).hexdigest()
        result["harness_sha256"] = hashlib.sha256((HERE / "benchmark.c").read_bytes()).hexdigest()
        result["opt_version"] = run([args.opt, "--version"])[0].strip()
        result["clang_version"] = run([args.clang, "--version"])[0].strip()
        cpuinfo = Path("/proc/cpuinfo")
        if cpuinfo.exists():
            result["cpu_model"] = next((line.split(":", 1)[1].strip()
                                        for line in cpuinfo.read_text().splitlines()
                                        if line.startswith("model name")), "unknown")
        rng = random.Random(6)
        for case, filename in (("simple", "kernel.ll"), ("reverse", "kernel_reverse.ll")):
            if args.case != "all" and args.case != case:
                continue
            source = HERE / filename
            case_out = args.out / case
            case_out.mkdir()
            case_result = {
                "kernel_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "profiles": {},
            }
            result["cases"][case] = case_result
            merit_only_ir = case_out / "merit-only.ll"
            run([args.opt, "-load-pass-plugin", plugin, "-passes=merit",
                 "-verify-each", "-S", source, "-o", merit_only_ir])
            before_branches = len(re.findall(r"^\s*br i1\b", source.read_text(), re.MULTILINE))
            after_branches = len(re.findall(r"^\s*br i1\b", merit_only_ir.read_text(), re.MULTILINE))
            case_result["kernel_conditional_branches"] = {
                "before": before_branches, "after_merit": after_branches}
            if after_branches >= before_branches:
                raise RuntimeError("MERIT did not eliminate the " + case + " kernel's branch")

            for profile, baseline_pipeline, merit_pipeline in (
                    ("standalone", "verify", "merit"),
                    ("o2", "default<O2>", "function(merit),default<O2>")):
                if args.pipeline != "all" and args.pipeline != profile:
                    continue
                label = case + "/" + profile
                profile_out = case_out / profile
                profile_out.mkdir()
                if profile == "standalone":
                    scope = ("Isolated MERIT effect with no middle-end optimization in the baseline; "
                             "this comparison cannot establish improvement over full O2")
                else:
                    scope = "Incremental effect of MERIT before the full O2 middle-end pipeline"
                profile_result = {
                    "baseline_pipeline": baseline_pipeline, "merit_pipeline": merit_pipeline,
                    "comparison_scope": scope,
                    "benchmarks": {}, "compile_process_seconds": {},
                    "binary_bytes": {}, "artifact_sha256": {},
                }
                case_result["profiles"][profile] = profile_result
                print(label + ": " + scope)
                executables = {}
                for variant, pipeline in (("baseline", baseline_pipeline),
                                          ("merit", merit_pipeline)):
                    output_ir = profile_out / (variant + ".ll")
                    command = [args.opt, "-S", "-verify-each", "-passes=" + pipeline]
                    if variant == "merit":
                        command += ["-load-pass-plugin", plugin]
                    command += [source, "-o", output_ir]
                    _, optimization_seconds = run(command)
                    obj = profile_out / (variant + ".o")
                    _, codegen_seconds = run([args.clang, "-O2", "-Xclang", "-disable-llvm-passes",
                                              "-c", output_ir, "-o", obj])
                    assembly = profile_out / (variant + ".s")
                    run([args.clang, "-O2", "-Xclang", "-disable-llvm-passes", "-S",
                         output_ir, "-o", assembly])
                    executable = (profile_out / variant).resolve()
                    _, link_seconds = run([args.clang, "-O2", "-std=c11", HERE / "benchmark.c",
                                           obj, "-o", executable])
                    executables[variant] = executable
                    profile_result["compile_process_seconds"][variant] = {
                        "opt": optimization_seconds, "clang_codegen": codegen_seconds,
                        "compile_harness_and_link": link_seconds,
                        "note": "Single process observation including startup; descriptive only",
                    }
                    profile_result["binary_bytes"][variant] = executable.stat().st_size
                    profile_result["artifact_sha256"][variant] = {
                        kind: hashlib.sha256(path.read_bytes()).hexdigest()
                        for kind, path in (("assembly", assembly), ("object", obj),
                                           ("executable", executable))
                    }
                hashes = profile_result["artifact_sha256"]
                equality = {kind: hashes["baseline"][kind] == hashes["merit"][kind]
                            for kind in ("assembly", "object", "executable")}
                profile_result["artifacts_identical"] = equality
                if equality["executable"]:
                    profile_result["interpretation"] = "Identical executables; timing variation measures experimental noise"
                    print(label + ": baseline and MERIT executables are identical (same-code control)")
                report_path.write_text(json.dumps(result, indent=2) + "\n")

                for distribution in ("random", "predictable", "alternating"):
                    calibration = calibrate(executables, case, distribution, args, rng)
                    summary = {"calibration": calibration, "raw_pairs": []}
                    profile_result["benchmarks"][distribution] = summary
                    report_path.write_text(json.dumps(result, indent=2) + "\n")
                    if not calibration["target_met"]:
                        print(label + "/" + distribution + ": calibration limit reached below target")
                    records = summary["raw_pairs"]
                    for trial in range(args.trials):
                        pair = measure_pair(executables, case, distribution, args.length,
                                            calibration["chosen_repeats"], rng)
                        pair["trial"] = trial
                        records.append(pair)
                        report_path.write_text(json.dumps(result, indent=2) + "\n")
                    ratios = [record["speedup"] for record in records]
                    summary.update({
                        "median_baseline_seconds": statistics.median(record["baseline"]["seconds"] for record in records),
                        "median_merit_seconds": statistics.median(record["merit"]["seconds"] for record in records),
                        "median_paired_speedup": statistics.median(ratios),
                        "paired_speedup_bootstrap_95pct_interval": bootstrap_interval(ratios),
                        "interval_method": "10000 resamples of paired ratios, percentile interval for median",
                    })
                    report_path.write_text(json.dumps(result, indent=2) + "\n")
                    lower, upper = summary["paired_speedup_bootstrap_95pct_interval"]
                    print(label + "/" + distribution + ": median paired speedup "
                          + format(summary["median_paired_speedup"], ".3f") + "x"
                          + " (95% interval " + format(lower, ".3f") + "-"
                          + format(upper, ".3f") + "x)")
        result["status"] = "completed"
    except (OSError, RuntimeError, ValueError) as error:
        result["status"] = "failed"
        result["error"] = str(error)
        raise
    finally:
        report_path.write_text(json.dumps(result, indent=2) + "\n")
    print("Results written to " + str(report_path))


if __name__ == "__main__":
    main()
