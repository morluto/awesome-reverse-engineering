"""Bounded Magika 1.0.3 check: PDF and empty bytes, not a malware verdict."""

from magika import Magika

PDF = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"
TEXT = b"plain text for a negative Magika check\n"


def label_of(result):
    output = getattr(result, "output", result)
    for name in ("label", "ct_label", "dl"):
        value = getattr(output, name, None)
        if isinstance(value, str) and value:
            return value
    raise SystemExit(f"Magika result has no label: {result!r}")


def main():
    identifier = Magika()
    pdf = identifier.identify_bytes(PDF)
    text = identifier.identify_bytes(TEXT)
    empty = identifier.identify_bytes(b"")
    pdf_label = label_of(pdf)
    text_label = label_of(text)
    empty_label = label_of(empty)
    if pdf_label != "pdf":
        raise SystemExit(f"expected pdf, found {pdf_label!r}")
    if text_label == "pdf":
        raise SystemExit("plain text was labeled pdf")
    if empty_label == "pdf":
        raise SystemExit("empty bytes were labeled pdf")
    print(
        f"Magika labeled the PDF fixture {pdf_label}, text {text_label}, empty {empty_label}"
    )


if __name__ == "__main__":
    main()
