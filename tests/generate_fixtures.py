"""Writes the golden fixtures for the Rust port (gdrc) from the current gdpc behavior.

Usage: .venv/bin/python tests/generate_fixtures.py
Output directory: $GDRC_FIXTURE_DIR, default ../../Rust/gdrc/tests/fixtures relative to the repo.
"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cases_block  # noqa: E402
import cases_block_state_tools  # noqa: E402
import cases_editor  # noqa: E402
import cases_editor_tools  # noqa: E402
import cases_geometry  # noqa: E402
import cases_nbt_tools  # noqa: E402
import cases_interface  # noqa: E402
import cases_lookup  # noqa: E402
import cases_minecraft_tools  # noqa: E402
import cases_model  # noqa: E402
import cases_transform  # noqa: E402
import cases_vector_tools  # noqa: E402
import cases_world_slice  # noqa: E402
from fixtures import GDRC_FIXTURE_DIR, writeFixture  # noqa: E402


MODULES = {
    "vector_tools": cases_vector_tools.fixtureData,
    "block_state_tools": cases_block_state_tools.fixtureData,
    "nbt_tools": cases_nbt_tools.fixtureData,
    "block": cases_block.fixtureData,
    "transform": cases_transform.fixtureData,
    "lookup": cases_lookup.fixtureData,
    "minecraft_tools": cases_minecraft_tools.fixtureData,
    "interface": cases_interface.fixtureData,
    "world_slice": cases_world_slice.fixtureData,
    "editor": cases_editor.fixtureData,
    "geometry": cases_geometry.fixtureData,
    "editor_tools": cases_editor_tools.fixtureData,
    "model": cases_model.fixtureData,
}


def main() -> None:
    for module, build in MODULES.items():
        writeFixture(module, build())
        print(f"wrote {module}")
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True, cwd=Path(__file__).parent).stdout.strip()
    (GDRC_FIXTURE_DIR / "SOURCE").write_text(f"Generated from gdpc (cmoyates/gdpc characterization-tests) at {commit}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
