"""Bounded pyelftools 0.33 check: one hand-built ELF64, not a format corpus."""

import importlib.metadata
import io
import struct

EXPECTED = "0.33"


def elf64_exec(entry=0x401000):
    """One LOAD segment and no section headers. Same layout as the LIEF example."""
    filesz = 64 + 56
    header = struct.pack(
        "<16sHHIQQQIHHHHHH",
        b"\x7fELF" + bytes([2, 1, 1]) + b"\x00" * 9,
        2,  # ET_EXEC
        62,  # EM_X86_64
        1,
        entry,
        64,  # e_phoff
        0,
        0,
        64,
        56,
        1,  # one program header
        64,
        0,
        0,
    )
    vaddr = entry & ~0xFFF
    program = struct.pack("<IIQQQQQQ", 1, 5, 0, vaddr, vaddr, filesz, filesz, 0x1000)
    return header + program


def main():
    installed = importlib.metadata.version("pyelftools")
    if installed != EXPECTED:
        raise SystemExit(f"expected pyelftools=={EXPECTED}, found {installed}")
    from elftools.common.exceptions import ELFError
    from elftools.elf.elffile import ELFFile

    blob = elf64_exec()
    parsed = ELFFile(io.BytesIO(blob))
    segment = next(parsed.iter_segments())
    assert parsed.header.e_machine == "EM_X86_64"
    assert parsed.header.e_type == "ET_EXEC"
    assert parsed.header.e_entry == 0x401000
    assert parsed.num_segments() == 1 and parsed.num_sections() == 0
    assert segment.header.p_type == "PT_LOAD"
    assert segment.header.p_vaddr == 0x401000
    assert segment.header.p_flags == 5

    try:
        ELFFile(io.BytesIO(blob[:20]))
    except ELFError:
        pass
    else:
        raise SystemExit("a 20-byte prefix was accepted")

    try:
        ELFFile(io.BytesIO(b"MZ" + blob[2:]))
    except ELFError:
        pass
    else:
        raise SystemExit("an MZ prefix was accepted")
    print(f"pyelftools {installed}: ELF64 ET_EXEC entry 0x401000, one PT_LOAD, short and MZ rejected")


if __name__ == "__main__":
    main()
