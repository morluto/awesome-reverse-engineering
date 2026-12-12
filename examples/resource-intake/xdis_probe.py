"""Bounded xdis 6.3.0 check: one CPython 3.11 code object, not a bytecode corpus."""

import importlib.metadata
import importlib.util
import marshal
import struct
import sys
import tempfile
from pathlib import Path

EXPECTED = "6.3.0"


def probe(n):
    return n + 7


def main():
    if sys.version_info[:2] != (3, 11):
        raise SystemExit(f"this check compiles with the host interpreter and expects CPython 3.11, found {sys.version}")
    installed = importlib.metadata.version("xdis")
    if installed != EXPECTED:
        raise SystemExit(f"expected xdis=={EXPECTED}, found {installed}")
    from xdis.bytecode import Bytecode
    from xdis.load import load_module
    from xdis.op_imports import get_opcode_module

    code = probe.__code__
    blob = importlib.util.MAGIC_NUMBER + struct.pack("<III", 0, 0, 0) + marshal.dumps(code)
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "probe.pyc"
        path.write_bytes(blob)
        loaded = load_module(str(path))
        version, co, implementation = loaded[0], loaded[3], loaded[4]
        assert version == (3, 11) and co.co_name == "probe" and 7 in co.co_consts
        opcodes = get_opcode_module(version, implementation)
        instructions = [(instr.opname, instr.argval) for instr in Bytecode(co, opcodes)]
        assert ("LOAD_FAST", "n") in instructions
        assert ("LOAD_CONST", 7) in instructions
        assert instructions[-1][0] == "RETURN_VALUE"

        bad = Path(directory) / "bad.pyc"
        bad.write_bytes(b"\x00\x00\x00\x00" + blob[4:])
        try:
            load_module(str(bad))
        except ImportError as exc:
            if "Unknown magic number" not in str(exc):
                raise
        else:
            raise SystemExit("an unknown magic number was accepted")
    print(f"xdis {installed}: CPython 3.11 probe loads, LOAD_CONST 7, unknown magic rejected")


if __name__ == "__main__":
    main()
