"""Stage the pinned public Q37 generator with authentic historical inputs."""

import argparse
from pathlib import Path
from shutil import copyfile

from qcompile.io import read_json, sha256, write_json

INTAKE_SHA256 = "fee3f517d5075be9a9814561df848d84901175e50ef9743679759589cb219b20"
PINS_SHA256 = "638061222690d40415bb3c04b4f2bcaa751bc8148d47481111abc54c14440665"
NARROW = Path("invsqrt/a/gen/src/work/c10/narrow")


def copy_verified(source: Path, destination: Path, digest: str, size: int) -> None:
    if source.stat().st_size != size or sha256(source) != digest:
        raise ValueError(f"Pinned input differs: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    copyfile(source, destination)
    if sha256(destination) != digest:
        raise ValueError(f"Copied input differs: {destination}")


def restore(package: Path, syed_narrow: Path, output: Path) -> None:
    intake = package / "intake.json"
    pins = package / "invsqrt/a/pins.json"
    if sha256(intake) != INTAKE_SHA256 or sha256(pins) != PINS_SHA256:
        raise ValueError("The source intake or historical file pins changed")
    source_files = read_json(intake)["files"]
    dependencies = read_json(pins)
    output.mkdir(parents=True, exist_ok=False)
    for path, entry in sorted(source_files.items()):
        copy_verified(package / path, output / path, entry["sha256"], entry["size"])

    for path, entry in sorted(dependencies.items()):
        target = output / NARROW / path
        if target.exists():
            raise ValueError(f"The restored path was already part of the package: {path}")
        copy_verified(syed_narrow / path, target, entry["sha256"], entry["bytes"])

    write_json(output / "restoration.json", {"intake_sha256": INTAKE_SHA256, "pins_sha256": PINS_SHA256,
        "driver_sha256": sha256(Path(__file__)), "verified_package_files": len(source_files),
        "restored_files": dependencies, "restored_bytes": sum(entry["bytes"] for entry in dependencies.values())})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("package", "syed_narrow", "output"):
        parser.add_argument(argument, type=Path)
    restore(**vars(parser.parse_args()))
