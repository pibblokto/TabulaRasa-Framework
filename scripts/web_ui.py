"""TabulaRasa web UI. Run: .venv\\Scripts\\python.exe scripts\\web_ui.py [port]"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from tabularasa.webapp import serve

if __name__ == "__main__":
    serve(int(sys.argv[1]) if len(sys.argv) > 1 else 8000)
