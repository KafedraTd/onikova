"""One-command local UI workbench: background server + client auto-login."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from client.main import main


if __name__ == "__main__":
    # Equivalent to: python -m client.main --dev
    main(["--dev", *sys.argv[1:]])
