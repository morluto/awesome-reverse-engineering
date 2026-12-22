"""Bounded Magika 1.0.3 check: three small inputs, not a malware verdict."""

from magika import Magika

CASES = {
    "pdf": b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n",
    "txt": b"plain text for a negative Magika check\n",
    "empty": b"",
}


def main():
    identifier = Magika()
    for expected, data in CASES.items():
        label = identifier.identify_bytes(data).output.label
        if label != expected:
            raise SystemExit(f"expected {expected}, found {label}")
    print(f"Magika labeled the fixtures {', '.join(CASES)}")


if __name__ == "__main__":
    main()
