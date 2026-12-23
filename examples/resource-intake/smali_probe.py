"""Bounded smali/baksmali 3.0.10 check: one self-authored class, not a real APK."""

import hashlib
import os
import shutil
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path
from urllib.request import urlopen

EXPECTED = "3.0.10"
GOOGLE = "https://dl.google.com/dl/android/maven2/com/android/tools/smali"
CENTRAL = "https://repo1.maven.org/maven2"
# The four published smali artifacts, then the runtime dependencies named in their POMs.
JARS = {
    f"{GOOGLE}/smali/3.0.10/smali-3.0.10.jar": "b54c34f7a1b769b1e637f8a26909c68f399c273f3e5cde3e308e91107c135305",
    f"{GOOGLE}/smali-baksmali/3.0.10/smali-baksmali-3.0.10.jar": "7d6578dfe5c44f1984b64268e91834432b0942d49e08186a501039dd92b58213",
    f"{GOOGLE}/smali-dexlib2/3.0.10/smali-dexlib2-3.0.10.jar": "688dee6a46962a4dd1774b64be926534b0b6504bfd5d5c9f89c0f5af284f50c1",
    f"{GOOGLE}/smali-util/3.0.10/smali-util-3.0.10.jar": "cc2ef8349765644e4b15371f2c9f77d69b5412a094a38fe5fd992a124b7322fe",
    f"{CENTRAL}/org/antlr/antlr-runtime/3.5.2/antlr-runtime-3.5.2.jar": "ce3fc8ecb10f39e9a3cddcbb2ce350d272d9cd3d0b1e18e6fe73c3b9389c8734",
    f"{CENTRAL}/com/google/guava/guava/31.1-android/guava-31.1-android.jar": "32ac2ed709d96d278b5d2e3e5cea178fa4939939c525fb647532f013308db309",
    f"{CENTRAL}/org/jcommander/jcommander/1.85/jcommander-1.85.jar": "fa7552d2831a2b20778d86851d093edca68fbc0a77f792b6223110e4fae67a70",
}

SMALI = """\
.class public Lprobe/Trace;
.super Ljava/lang/Object;
.source "Trace.java"

.method public static addSeven(I)I
    .registers 2
    .annotation runtime Lprobe/Mark;
        value = "trace"
    .end annotation

    .line 42
    add-int/lit8 v0, p0, 0x7

    return v0
.end method
"""
# Encoded by hand from the Dalvik formats 22b and 11x: with two registers, p0 is v1.
CODE = bytes.fromhex("d8000107" "0f00")


def fetch_jars(directory):
    paths = []
    for url, digest in JARS.items():
        with urlopen(url, timeout=60) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise SystemExit(f"digest mismatch for {url}")
        path = directory / url.rsplit("/", 1)[1]
        path.write_bytes(data)
        paths.append(str(path))
    return os.pathsep.join(paths)


def tool(java, classpath, name, *args):
    main_class = f"com.android.tools.smali.{name}.Main"
    return subprocess.run([java, "-cp", classpath, main_class, *map(str, args)], capture_output=True, text=True)


def normalized(text):
    lines = (line.strip() for line in text.splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def check_dex(dex):
    """Check the DEX header, instructions, and line number without using smali."""
    if dex[:8] != b"dex\n035\x00":
        raise SystemExit(f"unexpected DEX magic {dex[:8]!r}")
    if struct.unpack_from("<I", dex, 8)[0] != zlib.adler32(dex[12:]) or dex[12:32] != hashlib.sha1(dex[32:]).digest():
        raise SystemExit("DEX checksum or signature does not match its contents")
    if dex.count(CODE) != 1:
        raise SystemExit(f"expected one copy of {CODE.hex()} in the DEX")
    offset = dex.index(CODE)
    debug_info = struct.unpack_from("<I", dex, offset - 8)[0]
    if dex[debug_info] != 42:
        raise SystemExit(f"debug info starts at line {dex[debug_info]}, not 42")
    return offset


def main():
    java = os.environ.get("JAVA") or shutil.which("java")
    if not java:
        raise SystemExit("java was not found on PATH")

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        classpath = fetch_jars(root)

        for name in ("smali", "baksmali"):
            version = tool(java, classpath, name, "--version").stdout.split()[:2]
            if version != [name, EXPECTED]:
                raise SystemExit(f"expected {name} {EXPECTED}, found {version}")

        def assemble(source, name):
            path, output = root / f"{name}.smali", root / f"{name}.dex"
            path.write_text(source)
            return tool(java, classpath, "smali", "assemble", "-o", output, path), output

        def disassemble(data, name):
            path, output = root / f"{name}.dex", root / f"{name}-out"
            path.write_bytes(data)
            result = tool(java, classpath, "baksmali", "disassemble", "-o", output, path)
            listing = output / "probe" / "Trace.smali"
            return result, listing.read_text() if listing.is_file() else None

        result, output = assemble(SMALI, "trace")
        if result.returncode != 0 or not output.is_file():
            raise SystemExit(f"smali failed: {result.stderr.strip()}")
        dex = output.read_bytes()
        offset = check_dex(dex)

        result, listing = disassemble(dex, "copy")
        if result.returncode != 0 or listing is None:
            raise SystemExit(f"baksmali failed: {result.stderr.strip()}")
        if normalized(listing) != normalized(SMALI):
            raise SystemExit(f"disassembly differs from the source:\n{listing}")
        result, output = assemble(listing, "again")
        if not output.is_file() or output.read_bytes() != dex:
            raise SystemExit("reassembling the disassembly changed the DEX")

        # One changed operand byte must show up in the listing. The stale checksum is not reported.
        patched = bytearray(dex)
        patched[offset + 3] = 8
        result, listing = disassemble(bytes(patched), "patched")
        if listing is None or normalized(listing) != normalized(SMALI.replace("0x7", "0x8")):
            raise SystemExit("the patched operand was not disassembled as 0x8")
        if result.returncode != 0 or result.stderr:
            raise SystemExit(f"baksmali now reports the stale checksum: {result.stderr.strip()}")

        result, listing = disassemble(dex[:64], "short")
        if result.returncode == 0 or listing is not None or "too short" not in result.stderr:
            raise SystemExit("a 64-byte DEX prefix was not rejected as too short")

        # smali prints this error but still exits 0, so the missing output file is the reliable signal.
        result, output = assemble(SMALI.replace("0x7", "0x100"), "wide")
        if output.exists() or "256 cannot fit into a byte" not in result.stderr + result.stdout:
            raise SystemExit("an out-of-range lit8 operand was not rejected")
        if result.returncode != 0:
            raise SystemExit("smali now exits nonzero for an assembly error; update the documented limit")

    print(f"smali/baksmali {EXPECTED}: DEX round trip keeps line 42 and the annotation, short DEX and wide operand rejected")


if __name__ == "__main__":
    main()
