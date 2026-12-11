import argparse
import json
from pathlib import Path

from .exercise import ADAPTERS, INCIDENTS, compare, run_incident, smoke_passes


def main():
    parser = argparse.ArgumentParser(description="Exercise a search catalogue rollout.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--implementation", choices=ADAPTERS, default="seed")
    source.add_argument("--candidate", type=Path, help="Run a trusted local replacement for fake_config.py")
    parser.add_argument("--incident", choices=INCIDENTS, default="clean")
    parser.add_argument("--check", choices=("smoke", "contract"),
                        help="Return exit 1 if the selected observable check fails")
    args = parser.parse_args()
    if args.check == "smoke" and args.incident != "clean":
        parser.error("The ordinary smoke test exercises the clean rollout only.")
    implementation = args.candidate or args.implementation
    observed = run_incident(implementation, args.incident)
    result = {"implementation": str(implementation), "incident": args.incident, "observed": observed}
    passed = True
    if args.check == "contract":
        result["comparison"] = compare(run_incident("reference", args.incident), observed)
        passed = result["comparison"]["matches"]
    elif args.check == "smoke":
        passed = smoke_passes(observed)
    if args.check:
        result["check"] = {"name": args.check, "passed": passed}
    print(json.dumps(result, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
