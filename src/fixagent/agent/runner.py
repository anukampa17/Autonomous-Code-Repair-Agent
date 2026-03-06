from pathlib import Path
from fixagent.tools.commands import run_cmd
from fixagent.tools.fs import read_text
from fixagent.tools.patch import overwrite_file
from fixagent.agent.llm import propose_fix

from pathlib import Path

def collect_py_files(repo: Path, max_files: int = 20, max_kb: int = 200) -> str:
    """
    Collects contents of .py files in the target repo to provide context to the model.
    (For v1: keep it simple and limit size.)
    """
    blocks = []
    count = 0
    for p in sorted(repo.rglob("*.py")):
        # skip caches/venv if they exist inside demo repos
        if "__pycache__" in p.parts or ".pytest_cache" in p.parts:
            continue
        text = read_text(p)
        if len(text.encode("utf-8")) > max_kb * 1024:
            continue
        rel = p.relative_to(repo)
        blocks.append(f"\n# FILE: {rel}\n{text}")
        count += 1
        if count >= max_files:
            break
    return "\n".join(blocks)


def normalize_edit_path(repo_root: Path, p: str) -> str:
    p = p.strip().lstrip("/")

    # If model returned a path that includes the repo folder name, strip it
    repo_name = repo_root.name  # broken_math
    if p.startswith(repo_name + "/"):
        p = p[len(repo_name) + 1 :]

    # If model returned full path including parent dirs, try to make it relative
    # e.g. demo_repos/broken_math/math_utils.py -> math_utils.py
    parts = Path(p).parts
    if repo_name in parts:
        idx = parts.index(repo_name)
        p = str(Path(*parts[idx + 1 :]))

    return p

def run_once(repo: Path, test_cmd: str) -> None:
    # 1) Run tests
    result = run_cmd(test_cmd, cwd=str(repo))

    print("=== TEST CMD ===")
    print(result.cmd)
    print("=== EXIT CODE ===", result.returncode)
    print("=== STDOUT ===")
    print(result.stdout)
    print("=== STDERR ===")
    print(result.stderr)

    if result.returncode == 0:
        print("\n✅ Tests already pass. Nothing to do.")
        return

    # 2) For MVP, we “pretend” the model suggested this fix:
    # Replace the buggy function. (Next step will be to call OpenAI for this.)
    # 2) Build context for the model (all small .py files)
    repo_tree = "\n".join(str(p.relative_to(repo)) for p in sorted(repo.rglob("*")) if p.is_file())
    file_snippets = collect_py_files(repo)
    # 3) Ask model for edits
    plan = propose_fix(repo_tree=repo_tree, failing_output=result.stdout, file_snippets=file_snippets)

    print("\nEdits returned by model:")
    for e in plan["edits"]:
        print(" -", e["path"])
    for edit in plan["edits"]:
        print(f"Edit: {edit}")
        overwrite_file(repo, edit["path"], edit["new_content"])
    # fixed = content.replace("return a - b", "return a + b")
    # overwrite_file(repo, "math_utils.py", fixed)

    # 3) Re-run tests
    result2 = run_cmd(test_cmd, cwd=str(repo))
    print("\n=== AFTER PATCH ===")
    print("EXIT CODE:", result2.returncode)
    print(result2.stdout)
    print(result2.stderr)

    if result2.returncode == 0:
        print("✅ Fixed!")
    else:
        print("❌ Still failing (expected for MVP sometimes).")


# def run_till_fixed(repo: Path, test_cmd: str) -> None:
#     result = run_cmd(test_cmd, cwd=str(repo))
#     while result.returncode == 1:
#         print("=== TEST CMD ===")
#         print(result.cmd)
#         print("=== EXIT CODE ===", result.returncode)
#         print("=== STDOUT ===")
#         print(result.stdout)
#         print("=== STDERR ===")
#         print(result.stderr)

#         if result.returncode == 0:
#             print("\n✅ Tests already pass. Nothing to do.")
#             return

#         # 2) For MVP, we “pretend” the model suggested this fix:
#         # Replace the buggy function. (Next step will be to call OpenAI for this.)
#         # 2) Build context for the model (all small .py files)
#         repo_tree = "\n".join(str(p.relative_to(repo)) for p in sorted(repo.rglob("*")) if p.is_file())
#         file_snippets = collect_py_files(repo)
#         # 3) Ask model for edits
#         plan = propose_fix(repo_tree=repo_tree, failing_output=result.stdout, file_snippets=file_snippets)

#         print("\nEdits returned by model:")
#         for e in plan["edits"]:
#             print(" -", e["path"])
#         for edit in plan["edits"]:
#             print(f"Edit: {edit}")
#             overwrite_file(repo, edit["path"], edit["new_content"])
#         # fixed = content.replace("return a - b", "return a + b")
#         # overwrite_file(repo, "math_utils.py", fixed)

#         # 3) Re-run tests
#         result2 = run_cmd(test_cmd, cwd=str(repo))
#         print("\n=== AFTER PATCH ===")
#         print("EXIT CODE:", result2.returncode)
#         print(result2.stdout)
#         print(result2.stderr)

#         if result2.returncode == 0:
#             print("✅ Fixed!")
#             exit
#         else:
#             print("❌ Still failing (expected for MVP sometimes).")
#             continue

def is_test_file(p: str) -> bool:
    p = p.replace("\\", "/")
    name = p.split("/")[-1]
    return name.startswith("test_") or "/tests/" in f"/{p}/"

def run_till_fixed(repo: Path, test_cmd: str, max_iters: int = 5) -> None:
    for i in range(1, max_iters + 1):
        print(f"\n--- Iteration {i}/{max_iters} ---")

        result = run_cmd(test_cmd, cwd=str(repo))
        print("=== TEST CMD ===")
        print(result.cmd)
        print("=== EXIT CODE ===", result.returncode)
        print("=== STDOUT ===")
        print(result.stdout)
        print("=== STDERR ===")
        print(result.stderr)

        if result.returncode == 0:
            print("\n✅ Tests pass. Done.")
            return

        # Build context for the model
        repo_tree = "\n".join(
            str(p.relative_to(repo)) for p in sorted(repo.rglob("*")) if p.is_file()
        )
        file_snippets = collect_py_files(repo)

        # Ask model for edits
        plan = propose_fix(repo_tree=repo_tree, failing_output=result.stdout, file_snippets=file_snippets)

        print("\nEdits returned by model:")
        for e in plan["edits"]:
            print(" -", e["path"])

        # Apply edits (normalize path so it’s relative to repo)
        for edit in plan["edits"]:
            rel_path = normalize_edit_path(repo, edit["path"])
            print(f"Applying edit to: {rel_path}")
            if is_test_file(rel_path):
                print(f"🚫 Refusing to edit test file: {rel_path}")
                continue
            overwrite_file(repo, rel_path, edit["new_content"])

    print("\n❌ Reached max iterations; tests still failing.")