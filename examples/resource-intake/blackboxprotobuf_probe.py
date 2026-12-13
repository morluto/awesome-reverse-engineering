"""Bounded blackboxprotobuf 1.0.1 check: two hand-built messages, not a schema corpus."""

import importlib.metadata

EXPECTED = "1.0.1"


def main():
    installed = importlib.metadata.version("blackboxprotobuf")
    if installed != EXPECTED:
        raise SystemExit(f"expected blackboxprotobuf=={EXPECTED}, found {installed}")
    import blackboxprotobuf
    from google.protobuf.message import DecodeError

    # field 1: varint 7. field 2: length-delimited b"trace".
    message = b"\x08\x07\x12\x05trace"
    decoded, typedef = blackboxprotobuf.decode_message(message)
    assert decoded == {"1": 7, "2": b"trace"}
    assert typedef["1"]["type"] == "int" and typedef["2"]["type"] == "bytes"
    assert blackboxprotobuf.encode_message(decoded, typedef) == message

    # A second value for the same field number becomes a list. One value stays a scalar.
    repeated, repeated_type = blackboxprotobuf.decode_message(b"\x08\x01\x08\x02")
    assert repeated == {"1": [1, 2]} and repeated_type["1"]["type"] == "int"
    once, _ = blackboxprotobuf.decode_message(b"\x08\x01")
    assert once == {"1": 1}

    try:
        blackboxprotobuf.decode_message(b"\x12\x05tra")
    except DecodeError:
        pass
    else:
        raise SystemExit("a truncated length-delimited field was accepted")
    print(f"blackboxprotobuf {installed}: varint and bytes round-trip, repeated field is a list, short length rejected")


if __name__ == "__main__":
    main()
