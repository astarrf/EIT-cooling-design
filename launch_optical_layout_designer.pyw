"""Launch the installed app without a console, retaining local diagnostics."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP_DIR = ROOT / "Optical-Layout-Designer"
LOG_DIR = ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)

# GUI Python has no console streams. Uvicorn's formatter needs isatty(),
# and other dependencies may also write diagnostics during startup.
for name in ("stdout", "stderr"):
    if getattr(sys, name) is None:
        stream = (LOG_DIR / f"{name}.log").open("a", encoding="utf-8", buffering=1)
        setattr(sys, name, stream)
        if getattr(sys, f"__{name}__") is None:
            setattr(sys, f"__{name}__", stream)

os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".runtime-cache" / "matplotlib"))
os.chdir(APP_DIR)
sys.path.insert(0, str(APP_DIR))

from optolayout.app import main

if __name__ == "__main__":
    main()
