"""Bounded bbpb 1.4.2 check: two hand-built messages, not a schema corpus."""

import importlib.metadata

EXPECTED = "1.4.2"


def main():
    installed = importlib.metadata.version("bbpb")
    if installed != EXPECTED:
        raise SystemExit(f"expected bbpb=={EXPECTED}, found {installed}")
    import blackboxprotobuf
    from blackboxprotobuf.lib.exceptions import DecoderException

    # field 1: varint 7. field 2: length-delimited b"trace".
    # bbpb infers a UTF-8 payload as a string, not bytes.
    message = b"\x08\x07\x12\x05trace"
    decoded, typedef = blackboxprotobuf.decode_message(message)
    assert decoded == {"1": 7, "2": "trace"}
    assert typedef["1"]["type"] == "int" and typedef["2"]["type"] == "string"
    assert blackboxprotobuf.encode_message(decoded, typedef) == message

    # A second value for the same field number becomes a list. One value stays a scalar.
    repeated, repeated_type = blackboxprotobuf.decode_message(b"\x08\x01\x08\x02")
    assert repeated == {"1": [1, 2]} and repeated_type["1"]["type"] == "int"
    once, _ = blackboxprotobuf.decode_message(b"\x08\x01")
    assert once == {"1": 1}

    try:
        blackboxprotobuf.decode_message(b"\x12\x05tra")
    except DecoderException:
        pass
    else:
        raise SystemExit("a truncated length-delimited field was accepted")
    print(f"bbpb {installed}: varint and string round-trip, repeated field is a list, short length rejected")


if __name__ == "__main__":
    main()
