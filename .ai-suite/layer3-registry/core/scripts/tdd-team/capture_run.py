"""Run an explicit test command and bind fresh reports to the reviewed build."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from xml.etree.ElementTree import ParseError

from check_delivery import concrete, read, require


def snapshot(directory, contract):
    files = ["requirements.json", "design.json"] if "trace" in contract else []
    risks = contract.get("risks", [])
    require(isinstance(risks, list), "Declare risks as a list")
    if "architecture" in risks:
        files.append("architecture.json")
    if "interactive" in risks or (directory / "scene_plan.json").exists():
        files.append("scene_plan.json")
    if not files:
        return contract
    inputs = {}
    for name in files:
        path = directory / name
        require(path.is_file() and not path.is_symlink(), f"Provide the original {name}")
        inputs[name] = plan_id(read(path))
    return dict(contract=contract, inputs=inputs)


def locked(directory, contract):
    path = directory / "quality.lock.json"
    require(path.is_file() and not path.is_symlink(), "Freeze the quality plan before execution")
    saved = read(path)
    current = snapshot(directory, contract)
    identity = plan_id(saved)
    if identity != plan_id(current):
        before, after = saved.get("inputs"), current.get("inputs")
        changed = ["quality.json"]
        if isinstance(before, dict) and isinstance(after, dict):
            changed = sorted(k for k in before.keys() | after.keys()
                             if before.get(k) != after.get(k)) or changed
        raise ValueError(f"Reconcile frozen inputs {changed} and start a new evidence directory")
    return identity


def plan_id(contract):
    return hashlib.sha256(json.dumps(contract, sort_keys=True).encode()).hexdigest()


def digest(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size,
            f"Expected a fresh regular report: {path.name}")
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            result.update(block)
    return result.hexdigest()


def names(contract):
    return ["green.xml"] + (["coverage.json"] if "coverage" in contract else [])


def check_baseline(directory, identity):
    record = read(directory / "baseline_record.json")
    require(record.get("plan") == identity and concrete(record.get("build")),
            "Baseline does not match the frozen plan")
    value = digest(directory / "red.xml")
    require(record.get("digest") == value, "Restore the original baseline before retrying")
    return value


def check_run(directory, contract, build, identity, *, diagnostic=False):
    baseline = check_baseline(directory, identity)
    record = read(directory / "run_record.json")
    require(record.get("plan") == identity, "Capture results for the frozen plan")
    require(record.get("build") == build, "Rerun the selected build")
    if diagnostic:
        reports = record.get("reports")
        require(isinstance(reports, dict) and reports.get("red.xml") == baseline,
                "Capture fresh evidence before diagnosis")
        require(type(record.get("exit_code")) is int, "Capture the runner exit code")
        green = directory / "green.xml"
        if "green.xml" in reports:
            require(reports["green.xml"] == digest(green), "Restore the captured test report")
        else:
            require(record["exit_code"] != 0 and not green.exists() and not green.is_symlink(),
                    "Capture the current test report")
        return record["exit_code"]
    require(type(record.get("exit_code")) is int and record["exit_code"] == 0,
            "Test runner did not succeed")
    expected = {name: digest(directory / name) for name in ["red.xml", *names(contract)]}
    require(record.get("reports") == expected, "Run evidence changed. Capture a fresh run.")


def run_baseline(args, contract, identity):
    from quality_gate import outcomes, plan

    directory = args.directory
    expected = plan(contract)["baselines"]
    report = directory / "red.xml"
    record = directory / "baseline_record.json"
    for target in (report, record, directory / "green.xml", directory / "run_record.json"):
        require(not target.exists() and not target.is_symlink(), f"Preserve existing {target.name}")
    run = subprocess.run(args.command, timeout=args.timeout, stdout=sys.stderr)
    require(locked(directory, contract) == identity, "Frozen inputs changed during baseline")
    require(plan_id(read(directory / "quality.json")) == plan_id(contract), "Plan changed during baseline")
    require(run.returncode == (args.failure_exit if "failure" in expected.values() else 0),
            f"Unexpected baseline exit {run.returncode}")
    fingerprint = digest(report)
    observed = outcomes(report, False)
    for name, state in expected.items():
        require(observed.get(name) == ([] if state == "pass" else ["failure"]),
                f"Unexpected baseline for {name}")
    with record.open("x", encoding="utf-8") as stream:
        json.dump(dict(build=args.build, plan=identity, exit_code=run.returncode,
                       digest=fingerprint), stream)
    return dict(status="CAPTURED", build=args.build, reports=["red.xml"])


def capture(args):
    directory = args.directory
    contract = read(directory / "quality.json")
    identity = locked(directory, contract)
    require(concrete(args.build) and args.command and args.timeout > 0,
            "Provide a build, a positive timeout and a test command")
    if args.baseline:
        require(args.failure_exit > 0, "Select a nonzero assertion failure exit code")
        return run_baseline(args, contract, identity)
    baseline = check_baseline(directory, identity)
    for name in [*names(contract), "run_record.json"]:
        file = directory / name
        require(not file.exists() and not file.is_symlink(),
                f"Archive the previous {name} before running again")
    run = subprocess.run(args.command, timeout=args.timeout, stdout=sys.stderr)
    require(locked(directory, contract) == identity, "Frozen inputs changed during execution")
    require(plan_id(read(directory / "quality.json")) == plan_id(contract), "Plan changed during execution")
    require(check_baseline(directory, identity) == baseline, "Baseline changed during execution")
    hashes = {"red.xml": baseline}
    for name in names(contract):
        if run.returncode == 0 or (directory / name).exists():
            hashes[name] = digest(directory / name)
    with (directory / "run_record.json").open("x", encoding="utf-8") as stream:
        json.dump(dict(build=args.build, plan=identity, exit_code=run.returncode,
                       reports=hashes), stream)
    require(run.returncode == 0, f"Test runner exited {run.returncode}")
    return dict(status="CAPTURED", build=args.build, reports=sorted(hashes))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", required=True)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--failure-exit", type=int, default=1)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("directory", type=Path)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    try:
        result = capture(parser.parse_args())
    except (OSError, ValueError, RuntimeError, ParseError, subprocess.TimeoutExpired) as error:
        print(json.dumps(dict(status="BLOCKED", reason=str(error))))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
