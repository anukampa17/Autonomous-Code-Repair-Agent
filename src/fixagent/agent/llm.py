import json
from typing import Dict, Any
import re
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.2:3b"

SYSTEM = """
You are a careful coding assistant.

Core rules:
- The unit tests are the source of truth for expected behavior. Implement exactly what tests expect.
- NEVER modify test files (files named test_*.py or any file under a tests/ directory).
- ONLY edit existing source files that appear in the provided repo tree.
- Do NOT include markdown, triple backticks, or code fences.

Output:
Return output in ONE of these formats (no extra text):

FORMAT A (preferred): Valid JSON only, exactly:
{
  "edits": [
    {
      "path": "<relative/path/from/repo/root.py>",
      "new_content": "<FULL FILE CONTENT>"
    }
  ],
  "rationale": "<short reason>"
}

FORMAT B (fallback): FILE block(s) only, exactly:
# FILE: <relative/path/from/repo/root.py>
<full file content>
"""

def parse_model_output(text: str) -> dict:
    text = text.strip()

    # Try direct JSON
    try:
        return json.loads(text)
    except Exception:
        pass

    # Try extracting the largest JSON-looking block
    first = text.find("{")
    last = text.rfind("}")
    if first != -1 and last != -1 and last > first:
        candidate = text[first:last+1]
        try:
            return json.loads(candidate)
        except Exception:
            pass

    # Fallback: parse "# FILE:" blocks into edits
    blocks = re.findall(r"#\s*FILE:\s*(.+?)\n(.*?)(?=\n#\s*FILE:|\Z)", text, flags=re.S)
    if blocks:
        edits = [{"path": p.strip(), "new_content": c.strip() + "\n"} for p, c in blocks]
        return {"edits": edits, "rationale": "Parsed from FILE blocks."}

    raise ValueError(f"Could not parse model output as JSON or FILE blocks.\n{text}")

def _ollama_generate(prompt: str) -> str:
    payload: Dict[str, Any] = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
    }
    r = requests.post(OLLAMA_URL, json=payload, timeout=120)
    r.raise_for_status()
    return r.json()["response"]

def propose_fix(repo_tree: str, failing_output: str, file_snippets: str) -> dict:
    prompt = f"""{SYSTEM}

    Repo tree:
    {repo_tree}

    Failing test output:
    {failing_output}

    Relevant file snippets:
    {file_snippets}

    Task: Return the JSON object only.
    """
    
    raw = _ollama_generate(prompt)
    plan = parse_model_output(raw)
    return plan
    