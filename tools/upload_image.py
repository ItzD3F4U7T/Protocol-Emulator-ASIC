#!/usr/bin/env python3
"""Build a byte stream of PinForge SPI-loader frames from an assembled program."""
from __future__ import annotations
import argparse
from pathlib import Path
from assembler import assemble

CMD_WRITE = 0xA5
CMD_RUN = 0x5A
CMD_STOP = 0x3C


def build_upload_image(words: list[int], run: bool = True) -> bytes:
    if len(words) > 64:
        raise ValueError("PinForge program memory holds at most 64 instructions")
    output = bytearray((CMD_STOP, 0, 0, 0))
    for address, word in enumerate(words):
        output.extend((CMD_WRITE, address, (word >> 8) & 0xFF, word & 0xFF))
    if run:
        output.extend((CMD_RUN, 0, 0, 0))
    return bytes(output)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="assembly source file")
    parser.add_argument("-o", "--output", type=Path, required=True, help="output binary frame stream")
    parser.add_argument("--no-run", action="store_true", help="do not append the RUN command")
    args = parser.parse_args()
    words = assemble(args.source.read_text())
    args.output.write_bytes(build_upload_image(words, run=not args.no_run))
    print(f"wrote {args.output} ({len(words)} instructions, {args.output.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
