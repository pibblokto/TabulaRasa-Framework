"""Download llama.cpp Windows CUDA 13.5 x64 build (RTX 5080 / Blackwell).

Usage: python scripts/download_llama_cpp.py [--tag b13662]
Extracts into tools/llama.cpp/<tag>/ (gitignored).
"""

from __future__ import annotations

import argparse
import json
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="b13662")
    args = ap.parse_args()
    api = f"https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/{args.tag}"
    with urllib.request.urlopen(api) as resp:
        release = json.load(resp)
    dest = ROOT / "tools" / "llama.cpp" / args.tag
    dest.mkdir(parents=True, exist_ok=True)
    for name in (
        f"llama-{args.tag}-bin-win-cuda-13.5-x64.zip",
        "cudart-llama-bin-win-cuda-13.5-x64.zip",
    ):
        asset = next(a for a in release["assets"] if a["name"] == name)
        print(f"Downloading {name} ({asset['size'] / 1e6:.0f} MB)...")
        with urllib.request.urlopen(asset["browser_download_url"]) as resp, \
                (dest / name).open("wb") as fh:
            while chunk := resp.read(1 << 20):
                fh.write(chunk)
        with zipfile.ZipFile(dest / name) as z:
            z.extractall(dest)
        print(f"Extracted {name}")
    server = dest / "llama-server.exe"
    print(f"llama-server: {server} exists={server.exists()}")


if __name__ == "__main__":
    main()
