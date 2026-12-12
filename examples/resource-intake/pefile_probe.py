"""Bounded pefile 2024.8.26 check: one hand-built PE32, not a PE corpus."""

import importlib.metadata
import struct

EXPECTED = "2024.8.26"


def pe32():
    """PE32 console image: DOS stub, one .text section, a single ret at the entry."""
    e_lfanew = 0x80
    dos = bytearray(e_lfanew)
    dos[0:2] = b"MZ"
    struct.pack_into("<I", dos, 0x3C, e_lfanew)
    opt = bytearray(224)
    struct.pack_into("<H", opt, 0, 0x10B)  # PE32
    opt[2] = 14
    struct.pack_into("<I", opt, 16, 0x1000)  # AddressOfEntryPoint
    struct.pack_into("<I", opt, 28, 0x400000)  # ImageBase
    struct.pack_into("<I", opt, 32, 0x1000)  # SectionAlignment
    struct.pack_into("<I", opt, 36, 0x200)  # FileAlignment
    struct.pack_into("<H", opt, 40, 6)  # MajorOperatingSystemVersion
    struct.pack_into("<H", opt, 48, 6)  # MajorSubsystemVersion
    struct.pack_into("<I", opt, 56, 0x2000)  # SizeOfImage
    struct.pack_into("<I", opt, 60, 0x200)  # SizeOfHeaders
    struct.pack_into("<H", opt, 68, 3)  # IMAGE_SUBSYSTEM_WINDOWS_CUI
    struct.pack_into("<I", opt, 92, 16)  # NumberOfRvaAndSizes
    section = struct.pack(
        "<8sIIIIIIHHI",
        b".text\x00\x00\x00",
        1,  # VirtualSize
        0x1000,  # VirtualAddress
        0x200,  # SizeOfRawData
        0x200,  # PointerToRawData
        0,
        0,
        0,
        0,
        0x60000020,  # code | executable | readable
    )
    headers = bytes(dos) + b"PE\x00\x00" + struct.pack("<HHIIIHH", 0x14C, 1, 0, 0, 0, 224, 0x0102) + bytes(opt) + section
    if len(headers) > 0x200:
        raise SystemExit(f"headers are {len(headers)} bytes, past the 0x200 file alignment")
    return headers + b"\x00" * (0x200 - len(headers)) + b"\xC3" + b"\x00" * 0x1FF


def main():
    installed = importlib.metadata.version("pefile")
    if installed != EXPECTED:
        raise SystemExit(f"expected pefile=={EXPECTED}, found {installed}")
    import pefile

    blob = pe32()
    parsed = pefile.PE(data=blob)
    section = parsed.sections[0]
    assert parsed.FILE_HEADER.Machine == 0x14C
    assert parsed.FILE_HEADER.NumberOfSections == 1
    assert parsed.OPTIONAL_HEADER.Magic == 0x10B
    assert parsed.OPTIONAL_HEADER.AddressOfEntryPoint == 0x1000
    assert parsed.OPTIONAL_HEADER.ImageBase == 0x400000
    assert section.Name.rstrip(b"\x00") == b".text"
    assert section.PointerToRawData == 0x200
    assert blob[section.PointerToRawData] == 0xC3

    try:
        pefile.PE(data=blob[:40])
    except pefile.PEFormatError:
        pass
    else:
        raise SystemExit("a 40-byte prefix was accepted")

    broken = bytearray(blob)
    broken[0:2] = b"EL"
    try:
        pefile.PE(data=bytes(broken))
    except pefile.PEFormatError:
        pass
    else:
        raise SystemExit("a non-MZ prefix was accepted")
    print(f"pefile {installed}: PE32 entry 0x1000, .text ret, truncated and non-MZ rejected")


if __name__ == "__main__":
    main()
