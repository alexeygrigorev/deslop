"""unslop: flag AI-sounding sentences (deslop highlighter + rules) and fix them with Claude under deterministic gates."""
import os
import sys
from pathlib import Path

# the deslop repo: unslop reuses its scripts (fixable.py gates, windows.py) and catalog/tells.yaml
REPO = Path(os.environ.get("DESLOP_REPO") or Path(__file__).resolve().parents[2])
SCRIPTS = REPO / "scripts"
CATALOG = REPO / "catalog" / "tells.yaml"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
