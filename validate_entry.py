"""Validate the shiba barista PNG: signature, 1024x1024, non-blank."""

import os
import struct
import subprocess
import sys
import tempfile
import zlib


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, MAKEFUN_OUTPUT_DIR=tmp)
        run = subprocess.run([sys.executable, os.path.join(here, "main.py")],
                             env=env, capture_output=True, text=True)
        assert run.returncode == 0, run.stderr
        data = open(os.path.join(tmp, "entry.png"), "rb").read()

    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    width, height = struct.unpack(">II", data[16:24])
    assert (width, height) == (1024, 1024), f"size is {width}x{height}"

    pos, idat = 8, b""
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        if data[pos + 4:pos + 8] == b"IDAT":
            idat += data[pos + 8:pos + 8 + length]
        pos += 12 + length
    raw = zlib.decompress(idat)
    samples = {raw[i:i + 3] for i in range(1, len(raw), 4099)}
    assert len(samples) > 12, "image looks blank"
    print(f"OK: entry.png {width}x{height}, {len(data)} bytes, varied colour")
    return 0


if __name__ == "__main__":
    sys.exit(main())
