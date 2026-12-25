"""Write a downloaded raw file, replacing an older copy only after the new bytes are complete."""

import os
import tempfile
from pathlib import Path


def write_file(path: Path, payload: bytes) -> None:
    """Input: target path and bytes. Output: the file at path holds exactly these bytes."""
    path = Path(path)
    handle, name = tempfile.mkstemp(prefix=path.name + ".", suffix=".part", dir=path.parent)
    try:
        with os.fdopen(handle, "wb") as output:
            output.write(payload)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)
