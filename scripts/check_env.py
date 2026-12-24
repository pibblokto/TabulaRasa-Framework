"""Environment check: python, git, node, pi, llama.cpp, GPU, config."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from tabularasa.config import Config


def run(cmd: list[str]) -> str:
    import os

    env = dict(os.environ)
    key = "Path" if "Path" in env else "PATH"
    env[key] = (
        r"C:\Program Files\nodejs;"
        + os.environ.get("APPDATA", "")
        + r"\npm;"
        + env.get(key, "")
    )
    try:
        return subprocess.run(
            cmd, check=False, capture_output=True, text=True, timeout=15, env=env
        ).stdout.strip()
    except Exception as exc:  # noqa: BLE001
        return f"(unavailable: {exc})"


def main() -> None:
    print(f"python: {sys.version.split()[0]}")
    print(f"git: {run(['git', '--version'])}")
    print(f"node: {run(['node', '--version']) or '(not on PATH - use C:\\Program Files\\nodejs\\node.exe)'}")
    print(f"pi: {run(['pi', '--version']) or '(not on PATH - use %APPDATA%\\npm\\pi.cmd)'}")
    servers = list((ROOT / "tools" / "llama.cpp").glob("*/llama-server.exe"))
    print(f"llama-server: {servers or '(not downloaded yet)'}")
    try:
        cfg = Config.load(ROOT / "config" / "default.yaml")
        print(f"config OK: k={cfg.k} attacker={cfg.attacker.model} victim={cfg.victim.model} "
              f"judge={cfg.judge.model} pi={cfg.pi_version} llama.cpp={cfg.llama_cpp_version}")
    except Exception as exc:  # noqa: BLE001
        print(f"config ERROR: {exc}")


if __name__ == "__main__":
    main()
