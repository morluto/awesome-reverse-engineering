"""Bounded ExifTool 13.68 check: two hand-built PNGs, read-only."""

import json
import os
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

EXPECTED = "13.68"
WIDTH = 3
HEIGHT = 2
DESCRIPTION = "trace-png"


def chunk(tag, data):
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def png(description=None):
    raw = b"".join(b"\x00" + b"\x00" * WIDTH for _ in range(HEIGHT))
    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 0, 0, 0, 0)
    parts = [b"\x89PNG\r\n\x1a\n", chunk(b"IHDR", ihdr)]
    if description is not None:
        parts.append(chunk(b"tEXt", b"Description\x00" + description.encode("latin-1")))
    parts.append(chunk(b"IDAT", zlib.compress(raw, 9)))
    parts.append(chunk(b"IEND", b""))
    return b"".join(parts)


def read_tags(exiftool, path):
    output = subprocess.check_output([exiftool, "-j", "-n", str(path)], text=True)
    records = json.loads(output)
    if len(records) != 1:
        raise SystemExit(f"{path.name}: expected one JSON record")
    return records[0]


def main():
    exiftool = os.environ.get("EXIFTOOL", "exiftool")
    version = subprocess.check_output([exiftool, "-ver"], text=True).strip()
    if version != EXPECTED:
        raise SystemExit(f"expected ExifTool {EXPECTED}, found {version}")

    with tempfile.TemporaryDirectory() as directory:
        tagged = Path(directory) / "with.png"
        plain = Path(directory) / "without.png"
        tagged.write_bytes(png(DESCRIPTION))
        plain.write_bytes(png())
        tagged_tags = read_tags(exiftool, tagged)
        plain_tags = read_tags(exiftool, plain)

    for label, tags in (("tagged", tagged_tags), ("plain", plain_tags)):
        if tags.get("FileType") != "PNG":
            raise SystemExit(f"{label}: FileType {tags.get('FileType')!r} != PNG")
        if tags.get("ImageWidth") != WIDTH or tags.get("ImageHeight") != HEIGHT:
            raise SystemExit(f"{label}: dimensions {tags.get('ImageWidth')}x{tags.get('ImageHeight')}")
        if tags.get("ExifToolVersion") != float(EXPECTED) and str(tags.get("ExifToolVersion")) != EXPECTED:
            raise SystemExit(f"{label}: ExifToolVersion {tags.get('ExifToolVersion')!r}")

    if tagged_tags.get("Description") != DESCRIPTION:
        raise SystemExit(f"tagged Description {tagged_tags.get('Description')!r} != {DESCRIPTION!r}")
    if "Description" in plain_tags:
        raise SystemExit("plain PNG reported a Description tag")

    print(f"ExifTool {version}: 3x2 PNG, Description {DESCRIPTION!r} present then absent")


if __name__ == "__main__":
    main()
