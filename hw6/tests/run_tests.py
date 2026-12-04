#!/usr/bin/env python3
"""Check the actual opt plugin, then compare compiled before/after functions."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys


HERE = Path(__file__).resolve().parent


def run(command):
    result = subprocess.run([str(arg) for arg in command], text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        raise RuntimeError("Command failed: " + " ".join(map(str, command))
                           + "\n" + result.stdout + result.stderr)
    return result.stdout


def functions(text):
    return dict(re.findall(r"(?ms)^define[^\n]*@([\w]+)\([^\n]*\)[^{]*\{\n(.*?)^\}",
                           text))


def canonical(text):
    return "\n".join(line for line in text.splitlines()
                     if not line.startswith("; ModuleID ="))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--opt", default="opt")
    parser.add_argument("--clang", default="clang")
    parser.add_argument("--plugin", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=HERE.parent / "out" / "tests")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    report_path = args.out / "results.json"
    report = {"status": "running", "checks": [], "measurement_host": "local"}
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    try:
        report["opt_version"] = run([args.opt, "--version"]).strip()
        report["clang_version"] = run([args.clang, "--version"]).strip()
        for fixture in ("positive", "negative"):
            source = HERE / (fixture + ".ll")
            baseline = args.out / (fixture + ".baseline.ll")
            transformed = args.out / (fixture + ".merit.ll")
            repeated = args.out / (fixture + ".twice.ll")
            run([args.opt, "-S", "-passes=verify", source, "-o", baseline])
            plugin_options = ["-load-pass-plugin", args.plugin.resolve(),
                              "-passes=merit", "-verify-each", "-S"]
            run([args.opt, *plugin_options, source, "-o", transformed])
            run([args.opt, *plugin_options, transformed, "-o", repeated])
            before = baseline.read_text()
            after = transformed.read_text()
            assert canonical(after) == canonical(repeated.read_text()), fixture + " idempotence"
            report["checks"].append(fixture + " verifier and idempotence")
            original_functions, new_functions = functions(before), functions(after)
            assert original_functions.keys() == new_functions.keys(), "Function loss"
            assert original_functions, "Fixture function parser returned no functions"
            for name, body in new_functions.items():
                if fixture == "positive":
                    assert not re.search(r"\bbr i1\b", body), name + " kept conditional branch"
                else:
                    assert body == original_functions[name], name + " should be preserved"
                report["checks"].append(fixture + "/" + name)
            if fixture == "positive":
                array_body = new_functions["array_case"]
                assert len(re.findall(r"\bload i64\b", array_body)) == 1
                assert re.search(r"load i64.*align 4", array_body), "Load alignment must be weakened"
                assert "nsw" not in new_functions["different_flags"], "Path-specific nsw leaked"

        objects = []
        for variant, source in (("baseline", HERE / "positive.ll"),
                                ("merit", args.out / "positive.merit.ll")):
            renamed = args.out / ("runtime." + variant + ".ll")
            renamed.write_text(re.sub(r"@([\w]+)\(",
                                      lambda match: "@" + match[1] + "_" + variant + "(",
                                      source.read_text()))
            obj = args.out / ("runtime." + variant + ".o")
            run([args.clang, "-O2", "-Xclang", "-disable-llvm-passes",
                 "-c", renamed, "-o", obj])
            objects.append(obj)
        executable = args.out / ("runtime.exe" if sys.platform == "win32" else "runtime")
        run([args.clang, "-O2", "-std=c11", HERE / "runtime.c", *objects,
             "-o", executable])
        report["runtime"] = run([executable.resolve()]).strip()
        report["checks"].append("compiled differential execution")
        report["status"] = "passed"
        print(report["runtime"])
        print("PASS: " + str(len(report["checks"])) + " test groups")
    except (AssertionError, OSError, RuntimeError) as error:
        report["status"] = "failed"
        report["error"] = str(error)
        raise
    finally:
        report_path.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
