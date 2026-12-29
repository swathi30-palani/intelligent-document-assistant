"""Verify the local setup without starting Streamlit.

Run from the project root:  python scripts/check_setup.py
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

PACKAGES = [
    "streamlit",
    "dotenv",
    "pydantic",
    "pydantic_settings",
    "google.genai",
    "qdrant_client",
    "fastembed",
    "sentence_transformers",
    "huggingface_hub",
    "pypdf",
    "docx",
    "pytest",
]


def main() -> int:
    failures = 0

    print(f"Python {sys.version.split()[0]}")
    print("\n[1/3] Packages")
    for name in PACKAGES:
        try:
            importlib.import_module(name)
            print(f"  OK       {name}")
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"  MISSING  {name}  ({exc})")

    print("\n[2/3] Configuration")
    from config import (
        get_gemini_config,
        get_huggingface_config,
        get_qdrant_config,
    )

    print(f"  Gemini key set : {get_gemini_config().is_configured}")
    print(f"  Qdrant local   : {get_qdrant_config().is_configured}")
    print(f"  Qdrant path    : {get_qdrant_config().path}")
    print(f"  HF token set   : {get_huggingface_config().has_token} (optional)")

    print("\n[3/3] SQLite")
    from src.database import init_db

    print(f"  Database ready at {init_db()}")

    print("\nResult:", "ALL GOOD" if failures == 0 else f"{failures} package(s) missing")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
