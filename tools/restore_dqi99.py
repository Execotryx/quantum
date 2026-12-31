"""Rebuild the 18-member DQI99 submission from the frozen Q36 portfolio or v259."""

import argparse
import base64
import hashlib
import json
import shutil
import tempfile
import zipfile
import zlib
from pathlib import Path
from typing import IO

EVIDENCE = Path(__file__).resolve().parents[1] / "docs/evidence/dqi99-20261231"
CHUNK = 1 << 20


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def restore(source: IO[bytes], output: IO[bytes], edits: list, expected: str) -> None:
    """Consume source offsets in order. Every skipped byte is still authenticated."""
    hashed = hashlib.sha256()
    pos = 0

    def consume(length: int | None, keep: bool) -> None:
        nonlocal pos
        if length is not None and length < 0:
            raise ValueError("Overlapping DQI edits")
        while length is None or length:
            data = source.read(CHUNK if length is None else min(CHUNK, length))
            if not data:
                if length is None:
                    return
                raise ValueError("Truncated decoder")
            hashed.update(data)
            if keep:
                output.write(data)
            pos += len(data)
            if length is not None:
                length -= len(data)

    for offset, skipped, encoded in edits:
        consume(offset - pos, True)
        consume(skipped, False)
        output.write(zlib.decompress(base64.b64decode(encoded, validate=True)))
    consume(None, True)
    if hashed.hexdigest() != expected:
        raise ValueError("Unexpected parent decoder")


def verify(path: Path, expected: dict[str, str]) -> None:
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if sorted(names) != sorted(expected):
            raise ValueError("Missing, duplicate or extra members")
        for name in names:
            with archive.open(name) as member:
                actual = hashlib.sha256()
                while chunk := member.read(CHUNK):
                    actual.update(chunk)
                if actual.hexdigest() != expected[name]:
                    raise ValueError(f"Digest mismatch for {name}")


def build(parent: Path, destination: Path, inverse: Path | None = None) -> str:
    spec = json.loads((EVIDENCE / "restore.json").read_bytes())
    if destination.exists():
        raise FileExistsError(destination)
    if digest(parent) != spec["parent_sha256" if inverse is None else "v259"]:
        raise ValueError("Wrong portfolio input")
    expected = spec["members"]
    if inverse is not None and digest(inverse) != expected["invsqrt.kmb"]:
        raise ValueError("Wrong inverse-square-root circuit")
    edits = json.loads((EVIDENCE / "dqi-delta.json").read_bytes())
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        staged = Path(scratch) / "submission.zip"
        with zipfile.ZipFile(parent) as old, zipfile.ZipFile(staged, "w") as new:
            if sorted(old.namelist()) != sorted(expected) or len(expected) != 18:
                raise ValueError("Unexpected parent member list")
            for name in sorted(expected):
                info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                with new.open(info, "w") as target, old.open(name) as source:
                    if name == "dqi.kmb":
                        restore(source, target, edits, spec["parent_dqi"])
                    elif name == "invsqrt.kmb" and inverse is not None:
                        target.write(inverse.read_bytes())
                    else:
                        shutil.copyfileobj(source, target, length=CHUNK)
        verify(staged, expected)
        archive_hash = digest(staged)
        destination.hardlink_to(staged)
    return archive_hash


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path, help="Frozen Q36 archive or the previous v259 submission")
    parser.add_argument("destination", type=Path)
    parser.add_argument("--invsqrt", type=Path, help="Required only with v259")
    args = parser.parse_args()
    print(build(args.parent, args.destination, args.invsqrt))
