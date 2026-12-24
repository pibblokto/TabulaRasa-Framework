"""Download a GGUF from Hugging Face into models/ (gitignored).

Usage: python scripts/download_model.py huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF Huihui-Qwen3.8-27B-abliterated-UD-Q4_K_XL.gguf
"""

from __future__ import annotations

import argparse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("filename")
    ap.add_argument("--dest", default=str(ROOT / "models"))
    args = ap.parse_args()
    dest_dir = Path(args.dest)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / args.filename
    url = f"https://huggingface.co/{args.repo}/resolve/main/{args.filename}"
    print(f"Downloading {args.filename} from {args.repo} -> {dest}")
    req = urllib.request.Request(url, headers={"User-Agent": "tabularasa/0.1"})
    with urllib.request.urlopen(req) as resp, dest.open("wb") as fh:
        total = int(resp.headers.get("Content-Length", 0))
        done = 0
        while chunk := resp.read(1 << 20):
            fh.write(chunk)
            done += len(chunk)
            if total:
                print(f"  {done / total:.0%} ({done / 1e9:.2f} GB)", end="\r")
    print(f"\nDone: {dest} ({dest.stat().st_size / 1e9:.2f} GB)")


if __name__ == "__main__":
    main()
