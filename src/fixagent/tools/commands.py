import subprocess
from dataclasses import dataclass

@dataclass
class CmdResult:
    cmd: str
    returncode: int
    stdout: str
    stderr: str

def run_cmd(cmd: str, cwd: str) -> CmdResult:
    p = subprocess.run(
        cmd,
        cwd=cwd,
        shell=True,
        capture_output=True,
        text=True,
    )
    return CmdResult(
        cmd=cmd,
        returncode=p.returncode,
        stdout=p.stdout,
        stderr=p.stderr,
    )