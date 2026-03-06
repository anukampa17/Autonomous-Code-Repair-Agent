from pathlib import Path
from .fs import write_text

def overwrite_file(repo_root: Path, rel_path: str, new_content: str) -> None:
    target = (repo_root / rel_path).resolve()
    repo_root = repo_root.resolve()
    if repo_root not in target.parents and target != repo_root:
        raise ValueError("Refusing to write outside repo root.")
    write_text(target, new_content)