"""Content-addressed immutable acquisition of the official NASA archive."""

import hashlib
import json
import os
import tempfile
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path

URL = "https://zenodo.org/records/15346912/files/CMAPSSData.zip?download=1"
FILES = ["train_FD001.txt", "test_FD001.txt", "RUL_FD001.txt"]


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def acquire(
    root: Path, archive: Path | None = None, synthetic: bool = False, source_url: str | None = None
) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as temporary:
        stage = Path(temporary)
        target = stage / "source.zip"
        if archive:
            target.write_bytes(archive.read_bytes())
        else:
            with urllib.request.urlopen(URL, timeout=60) as response:
                target.write_bytes(response.read())
        digest = sha256(target)
        destination = root / ("synthetic" if synthetic else "nasa") / "FD001" / digest
        with zipfile.ZipFile(target) as bundle:
            for name in FILES:
                content = bundle.read(name)
                (stage / name).write_bytes(content)
            if "readme.txt" in bundle.namelist():
                (stage / "readme.txt").write_bytes(bundle.read("readme.txt"))
        manifest = {
            "archive_sha256": digest,
            "subset": "FD001",
            "synthetic": synthetic,
            "source": source_url or (str(archive.resolve()) if archive else URL),
            "acquired_at": datetime.now(UTC).isoformat(),
            "files": {name: sha256(stage / name) for name in FILES},
        }
        if destination.exists():
            existing = json.loads((destination / "manifest.json").read_text())
            if sha256(destination / "source.zip") != digest:
                raise ValueError("Bronze archive integrity violation")
            if existing["files"] != manifest["files"]:
                raise ValueError("Bronze manifest integrity violation")
            for name, checksum in existing["files"].items():
                if sha256(destination / name) != checksum:
                    raise ValueError("Bronze integrity violation")
            return destination
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2))
        destination.parent.mkdir(parents=True, exist_ok=True)
        os.rename(stage, destination)
        return destination
