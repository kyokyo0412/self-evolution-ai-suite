"""Run user-selected Python agent and evaluator adapters in fresh case directories."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from check_delivery import concrete, fields, match, read, require, unique


def invoke(adapter, directory, payload, timeout):
    process = subprocess.run([sys.executable, "-I", str(adapter.resolve())], cwd=directory,
                             input=json.dumps(payload), capture_output=True,
                             encoding="utf-8", timeout=timeout)
    require(process.returncode == 0, f"{directory.name}: {adapter.name} exited {process.returncode}")
    result = json.loads(process.stdout, object_pairs_hook=unique)
    require(isinstance(result, dict), "Expected a JSON adapter response")
    return result


def run_case(args, name, case):
    work = args.output / name
    work.mkdir()
    request = dict(case=name, prompt=case["prompt"], model=args.model, seed=args.seed,
                   budget=args.budget, suite=args.suite)
    agent = invoke(args.agent, work, request, args.timeout)
    require(agent.get("model") == args.model, f"{name}: model mismatch")
    tokens = agent.get("tokens")
    require(type(tokens) is int and 0 < tokens <= args.budget, f"{name}: invalid token usage")
    verdict = invoke(args.judge, work, dict(case=name, **case), args.timeout)
    fields(name, verdict, "evidence")
    checks = verdict.get("checks")
    require(isinstance(checks, dict) and all(type(x) is bool for x in checks.values()),
            f"{name}: expected boolean observations")
    match(set(case["checks"]), checks.keys())
    log = args.output / f"{name}.json"
    with log.open("x", encoding="utf-8") as stream:
        json.dump(dict(request=request, tokens=tokens, checks=checks, evidence=verdict["evidence"]), stream)
    return dict(tokens=tokens, evidence=log.name, checks=checks)


def run(args):
    require(args.budget > 0 and args.timeout > 0, "Use positive per-case limits")
    require(all(map(concrete, (args.model, args.suite, args.seed))), "Identify trial conditions")
    require(args.agent.is_file() and args.judge.is_file() and not args.agent.samefile(args.judge),
            "Select separate trusted agent and evaluator adapters")
    catalog = read(Path(__file__).with_name("benchmark_cases.json"))
    args.output.mkdir(mode=0o700)
    cases = {name: run_case(args, name, case) for name, case in catalog.items()}
    report = args.output / "run.json"
    with report.open("x", encoding="utf-8") as stream:
        json.dump(dict(model=args.model, suite=args.suite, seed=args.seed, budget=args.budget,
                       cases=cases), stream, indent=2)
    return dict(status="CAPTURED", report=str(report), cases=len(cases))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    for option in ("model", "suite", "seed"):
        parser.add_argument("--" + option, required=True)
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--agent", type=Path, required=True)
    parser.add_argument("--judge", type=Path, required=True)
    try:
        print(json.dumps(run(parser.parse_args())))
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        print(json.dumps(dict(status="BLOCKED", reason=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
