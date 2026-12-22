"""Bounded ROPgadget 7.7 check: one raw x86-64 pop/ret sequence, not a full exploit chain."""

import os
import subprocess
import tempfile
from pathlib import Path

EXPECTED = "ROPgadget v7.7"
GADGET = bytes.fromhex("5fc3")  # pop rdi; ret
NEGATIVE = bytes.fromhex("5f90c3")  # pop rdi; nop; ret


def run_ropgadget(binary, extra=None):
    command = [
        os.environ.get("ROPGADGET", "ROPgadget"),
        "--binary",
        str(binary),
        "--rawArch",
        "x86",
        "--rawMode",
        "64",
        "--only",
        "pop|ret",
    ]
    if extra:
        command.extend(extra)
    return subprocess.run(command, capture_output=True, text=True)


def main():
    version = subprocess.check_output(
        [os.environ.get("ROPGADGET", "ROPgadget"), "--version"],
        text=True,
        stderr=subprocess.STDOUT,
    )
    if EXPECTED not in version:
        raise SystemExit(f"expected {EXPECTED}, found {version.strip()!r}")

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        gadget = root / "gadget.bin"
        gadget.write_bytes(GADGET)
        found = run_ropgadget(gadget)
        if found.returncode != 0:
            raise SystemExit(found.stderr.strip() or found.stdout.strip())
        if "pop rdi ; ret" not in found.stdout:
            raise SystemExit(f"missing pop rdi ; ret in:\n{found.stdout}")

        negative = root / "negative.bin"
        negative.write_bytes(NEGATIVE)
        missed = run_ropgadget(negative)
        if missed.returncode != 0:
            raise SystemExit(missed.stderr.strip() or missed.stdout.strip())
        if "pop rdi ; ret" in missed.stdout:
            raise SystemExit("nop between pop and ret was reported as a gadget")

        empty = root / "empty.bin"
        empty.write_bytes(b"")
        refused = run_ropgadget(empty)
        if refused.returncode == 0 and "pop rdi ; ret" in refused.stdout:
            raise SystemExit("empty input produced the pop/ret gadget")

    print("ROPgadget 7.7 found pop rdi ; ret in 5fc3 and not in 5f90c3")


if __name__ == "__main__":
    main()
