"""Bounded libplist 2.8.1 check: one binary plist through plistutil, not a device dump."""

import os
import plistlib
import subprocess
import tempfile
from pathlib import Path

EXPECTED = "2.8.1"
FIXTURE = {
    "name": "trace",
    "count": 7,
    "flag": True,
    "payload": b"trace-bytes",
    "nested": {"ratio": 1.5, "items": [1, "two"]},
}


def run_plistutil(plistutil, source, destination, fmt):
    result = subprocess.run(
        [plistutil, "-i", str(source), "-o", str(destination), "-f", fmt],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit(f"plistutil -f {fmt} failed: {result.stderr.strip() or result.stdout.strip()}")


def main():
    plistutil = os.environ.get("PLISTUTIL", "plistutil")
    version_out = subprocess.check_output([plistutil, "--version"], text=True, stderr=subprocess.STDOUT)
    if EXPECTED not in version_out:
        raise SystemExit(f"expected plistutil {EXPECTED}, found {version_out.strip()!r}")

    binary = plistlib.dumps(FIXTURE, fmt=plistlib.FMT_BINARY)
    if not binary.startswith(b"bplist00"):
        raise SystemExit("plistlib did not write a binary plist")
    if plistlib.loads(binary) != FIXTURE:
        raise SystemExit("plistlib could not round-trip the fixture")

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / "in.plist"
        xml_path = root / "out.xml"
        back = root / "back.plist"
        source.write_bytes(binary)
        run_plistutil(plistutil, source, xml_path, "xml")
        xml = xml_path.read_bytes()
        if b"<plist" not in xml or b"trace-bytes" not in xml:
            # binary data is base64 in XML; the key and string still have to appear
            if b"<plist" not in xml or b"trace" not in xml:
                raise SystemExit("XML output is missing the plist root or the trace string")
        parsed_xml = plistlib.loads(xml)
        if parsed_xml != FIXTURE:
            raise SystemExit("XML conversion changed a nested value or the byte payload")
        run_plistutil(plistutil, xml_path, back, "bin")
        restored = plistlib.loads(back.read_bytes())
        if restored != FIXTURE:
            raise SystemExit("binary round trip changed a nested value or the byte payload")
        if restored["payload"] != b"trace-bytes":
            raise SystemExit("byte payload was decoded as text")

        cut = root / "cut.plist"
        cut.write_bytes(binary[:16])
        failed = subprocess.run(
            [plistutil, "-i", str(cut), "-o", str(root / "cut.xml"), "-f", "xml"],
            capture_output=True,
            text=True,
        )
        if failed.returncode == 0:
            raise SystemExit("a 16-byte prefix of the binary plist was accepted")

    print(f"libplist {EXPECTED}: binary/XML round trip keeps bytes, 16-byte prefix rejected")


if __name__ == "__main__":
    main()
