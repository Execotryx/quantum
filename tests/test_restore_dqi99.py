import base64
import hashlib
import zlib
from io import BytesIO
from zipfile import ZipFile

import pytest

from tools.restore_dqi99 import build, restore, verify


def test_insert_and_skip():
    data = b"123abcdef456"
    code = base64.b64encode(zlib.compress(b"!")).decode()
    repaired = BytesIO()
    restore(BytesIO(data), repaired, [[0, 0, code], [3, 6, code]], hashlib.sha256(data).hexdigest())
    assert repaired.getvalue() == b"!123!456"
    with pytest.raises(ValueError, match="parent decoder"):
        restore(BytesIO(data), BytesIO(), [[3, 6, code]], hashlib.sha256(b"123456").hexdigest())


def test_reject_bad_inputs(tmp_path):
    parent = tmp_path / "parent.zip"
    output = tmp_path / "submission.zip"
    with ZipFile(parent, "w") as archive:
        archive.writestr("dqi.kmb", b"trial")
    with pytest.raises(ValueError, match="Wrong portfolio"):
        build(parent, output)
    assert not output.exists()
    with pytest.raises(ValueError, match="Digest mismatch"):
        verify(parent, {"dqi.kmb": "0" * 64})
    with pytest.raises(ValueError, match="Missing"):
        verify(parent, {})
    output.write_bytes(b"previous")
    with pytest.raises(FileExistsError):
        build(parent, output)
    assert output.read_bytes() == b"previous"
