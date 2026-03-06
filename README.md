# AgentFix
Agentic debugging assistant that runs pytest, reads failures, proposes fixes via a local LLM, applies patches, and re-runs tests until passing.

## Run
```bash
PYTHONPATH=src python -m fixagent.cli --repo demo_repos/two_bugs --test "pytest -q"