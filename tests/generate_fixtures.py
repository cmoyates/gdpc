"""Writes the golden fixtures for the Rust port (gdrc) from the current gdpc behavior.

Usage: .venv/bin/python tests/generate_fixtures.py
Output directory: $GDRC_FIXTURE_DIR, default ../../Rust/gdrc/tests/fixtures relative to the repo.
"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cases_vector_tools  # noqa: E402
from fixtures import GDRC_FIXTURE_DIR, writeFixture  # noqa: E402


MODULES = {
    "vector_tools": cases_vector_tools.fixtureData,
}


def main() -> None:
    for module, build in MODULES.items():
        writeFixture(module, build())
        print(f"wrote {module}")
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True, cwd=Path(__file__).parent).stdout.strip()
    (GDRC_FIXTURE_DIR / "SOURCE").write_text(f"Generated from gdpc (cmoyates/gdpc characterization-tests) at {commit}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
