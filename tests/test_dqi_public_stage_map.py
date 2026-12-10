from mmap import ACCESS_READ, mmap
from pathlib import Path

from tools.dqi_public_stage_map import locate_landmark


def test_landmark_requires_unique_ordered_line_start(tmp_path: Path) -> None:
    path = tmp_path / "circuit.kmx"
    path.write_bytes(b"X q0\nCX q0 q1\nX q2\nX q3\nX q2\n")
    with path.open("rb") as stream, mmap(stream.fileno(), 0, access=ACCESS_READ) as kmx:
        assert locate_landmark(kmx, b"CX q0 q1\n", 0) == 5
        assert locate_landmark(kmx, b"CX q0 q1\n", 5) is None
        assert locate_landmark(kmx, b"X q0 q1\n", 0) is None
        assert locate_landmark(kmx, b"X q2\n", 0) is None
