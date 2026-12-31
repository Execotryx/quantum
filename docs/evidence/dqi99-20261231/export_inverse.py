"""Export the two inverse circuits for local analysis using the official reader."""

import hashlib
import importlib
import json
import sys
import tempfile
import zipfile
from pathlib import Path

root = Path("/kaggle/input")
sys.path.insert(0, str(next(root.rglob("kickmix.so")).parent))
km = importlib.import_module("kickmix")
pins = {
    "alternate": "54879dd23bfb291e5bb74963ac31430bacc6dbb319b57ec6a978a92be398b0fe",
    "original": "56938053beb580577bfbd63c43619f4cb80f5b9ed845e6838626166d17e809e5",
}
with tempfile.TemporaryDirectory() as tmp:
    for name, expected in pins.items():
        with zipfile.ZipFile(next(root.rglob(name + ".bin"))) as z:
            content = z.read("invsqrt.kmb")
        assert hashlib.sha256(content).hexdigest() == expected
        p = Path(tmp) / "input.kmb"
        p.write_bytes(content)
        c = km.Circuit.from_file(p, format="kmb")
        out = Path(name + ".kmx")
        c.to_file(out, format="kmx")
        check = km.Circuit.from_file(out, format="kmx")
        check.to_file(p, format="kmb")
        identical = p.read_bytes() == content
        print(
            json.dumps(
                {
                    "name": name,
                    "source": expected,
                    "kmx": hashlib.sha256(out.read_bytes()).hexdigest(),
                    "lossless": identical,
                }
            )
        )
        assert identical
