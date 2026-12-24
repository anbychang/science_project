"""Write a downloaded raw file without replacing an existing source."""

import os
from pathlib import Path


def write_new(path: Path, payload: bytes) -> None:
    """Input: target path and bytes. Output: new local file without overwrite."""
    if path.exists():
        raise FileExistsError(path)
    temporary_path = path.with_suffix(path.suffix + ".part")
    created_temporary = False
    try:
        with temporary_path.open("xb") as output:
            created_temporary = True
            output.write(payload)
        os.rename(temporary_path, path)
    finally:
        if created_temporary:
            temporary_path.unlink(missing_ok=True)
