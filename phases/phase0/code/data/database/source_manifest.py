"""Write and read raw-file manifests that fix which files a build may use."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from phases.phase0.code.data.geomagnetic.down_supermag_sme import sha256_file

INVENTORY_NOTE = "Inventory of local files; not recorded at download time."


def write_inventory_manifest(folder, patterns, manifest_name):
    """Input: raw folder, [glob pattern, ...], new manifest name. Output: manifest path.
    Files are listed in sorted name order, which is the order a build reads them."""
    folder = Path(folder)
    manifest_path = folder / manifest_name
    if manifest_path.exists():
        raise FileExistsError(manifest_path)
    names = sorted({path.name for pattern in patterns for path in folder.glob(pattern)})
    if not names:
        raise ValueError(f"No files match {patterns} in {folder}.")
    manifest = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "note": INVENTORY_NOTE,
        "files": [{"name": name, "sha256": sha256_file(folder / name)} for name in names],
    }
    with manifest_path.open("x", encoding="utf-8") as output:
        json.dump(manifest, output, indent=2)
        output.write("\n")
    return manifest_path


def manifest_files(manifest_path, prefix=""):
    """Input: manifest {files: [{name, sha256}]}, optional name prefix. Output: [verified Path, ...]."""
    manifest_path = Path(manifest_path)
    records = json.loads(manifest_path.read_text(encoding="utf-8"))["files"]
    paths = []
    for record in records:
        if not record["name"].startswith(prefix):
            continue
        path = manifest_path.parent / record["name"]
        if sha256_file(path) != record["sha256"]:
            raise ValueError(f"Source file differs from its manifest: {path}")
        paths.append(path)
    if not paths:
        raise ValueError(f"No {prefix or 'source'} files listed in {manifest_path}.")
    return paths


def main():
    """Input: FOLDER MANIFEST_NAME PATTERN... Output: new inventory manifest path."""
    if len(sys.argv) < 4:
        raise SystemExit("Usage: FOLDER MANIFEST_NAME PATTERN...")
    print(write_inventory_manifest(sys.argv[1], sys.argv[3:], sys.argv[2]))


if __name__ == "__main__":
    main()
