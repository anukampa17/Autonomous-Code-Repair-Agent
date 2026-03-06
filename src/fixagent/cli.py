import argparse
from pathlib import Path
from fixagent.agent.runner import run_once
from fixagent.agent.runner import run_till_fixed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="Path to target repo")
    ap.add_argument("--test", required=True, help='Test command, e.g. "pytest -q"')
    args = ap.parse_args()

    run_till_fixed(Path(args.repo), args.test)

if __name__ == "__main__":
    main()