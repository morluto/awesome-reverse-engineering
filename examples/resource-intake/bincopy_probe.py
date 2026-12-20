"""Bounded bincopy 20.1.1 check: two Intel HEX ranges, not a firmware corpus."""

import importlib.metadata

EXPECTED = "20.1.1"
RANGE_A = (0x1000, bytes([0xDE, 0xAD]))
RANGE_B = (0x1010, bytes([0xBE, 0xEF]))


def ihex_record(count, address, rectype, data):
    body = bytes([count, (address >> 8) & 0xFF, address & 0xFF, rectype]) + data
    checksum = ((~sum(body) + 1) & 0xFF)
    return ":" + body.hex().upper() + f"{checksum:02X}"


def fixture():
    lines = [
        ihex_record(2, 0, 4, bytes([0x00, 0x00])),
        ihex_record(2, RANGE_A[0], 0, RANGE_A[1]),
        ihex_record(2, RANGE_B[0], 0, RANGE_B[1]),
        ihex_record(0, 0, 1, b""),
    ]
    return "\n".join(lines) + "\n"


def segments(image):
    return [(segment.address, bytes(segment.data)) for segment in image.segments]


def main():
    installed = importlib.metadata.version("bincopy")
    if installed != EXPECTED:
        raise SystemExit(f"expected bincopy=={EXPECTED}, found {installed}")
    import bincopy

    text = fixture()
    image = bincopy.BinFile()
    image.add_ihex(text)
    expected = [RANGE_A, RANGE_B]
    if segments(image) != expected:
        raise SystemExit(f"Intel HEX segments {segments(image)!r} != {expected!r}")

    srec = image.as_srec()
    from_srec = bincopy.BinFile()
    from_srec.add_srec(srec)
    if segments(from_srec) != expected:
        raise SystemExit("S-Record round trip changed an address or payload")

    filled = bincopy.BinFile()
    filled.add_ihex(text)
    filled.fill()
    gap = bytes([0xFF]) * (RANGE_B[0] - (RANGE_A[0] + len(RANGE_A[1])))
    filled_expected = [(RANGE_A[0], RANGE_A[1] + gap + RANGE_B[1])]
    if segments(filled) != filled_expected:
        raise SystemExit(f"gap fill {segments(filled)!r} != {filled_expected!r}")

    broken = text.replace(ihex_record(2, RANGE_B[0], 0, RANGE_B[1]), ":02101000BEEF00")
    try:
        bad = bincopy.BinFile()
        bad.add_ihex(broken)
    except bincopy.Error as exc:
        if "crc" not in str(exc).lower() and "checksum" not in str(exc).lower():
            raise SystemExit(f"bad checksum raised an unexpected error: {exc}") from exc
    else:
        raise SystemExit("a corrupt Intel HEX checksum was accepted")

    print(
        f"bincopy {installed}: ranges 0x1000/0x1010 survive S-Record, "
        "gap fills with 0xFF, bad checksum rejected"
    )


if __name__ == "__main__":
    main()
