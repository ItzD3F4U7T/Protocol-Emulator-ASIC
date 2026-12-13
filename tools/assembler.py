#!/usr/bin/env python3
"""Minimal two-pass assembler for PinForge's 16-bit v0.1 ISA."""
from __future__ import annotations
import argparse
import re
from pathlib import Path

REG_RE = re.compile(r"R([0-3])$", re.IGNORECASE)
PIN_RE = re.compile(r"(UO|UI|IO|U)([0-7])$", re.IGNORECASE)
OPS = {"NOP": 0x0, "LDI": 0x1, "OUT": 0x2, "DIR": 0x3,
       "IN": 0x4, "WAIT": 0x5, "SHL": 0x6, "SHR": 0x7,
       "JMP": 0x8, "JNZ": 0x9, "OUTBIT": 0xA,
       "INSHIFT": 0xB, "WAITPIN": 0xC, "DEC": 0xD,
       "OUTIO": 0xE, "HALT": 0xF}


def number(token: str) -> int:
    return int(token.strip(), 0)


def reg(token: str) -> int:
    match = REG_RE.fullmatch(token.strip())
    if not match:
        raise ValueError(f"invalid register: {token}")
    return int(match.group(1))


def pin(token: str) -> tuple[int, int]:
    match = PIN_RE.fullmatch(token.strip())
    if not match:
        raise ValueError(f"invalid pin: {token}")
    kind = match.group(1).upper()
    index = int(match.group(2))
    if kind == "UI":
        return 0, index
    if kind in ("IO", "U"):
        return 1, index
    if kind == "UO":
        return 2, index
    raise ValueError(f"invalid pin kind: {token}")


def split_args(text: str) -> list[str]:
    return [part.strip() for part in text.split(",") if part.strip()]


def parse_source(text: str):
    labels: dict[str, int] = {}
    statements: list[tuple[int, str, list[str]]] = []
    pc = 0
    for line_no, raw in enumerate(text.splitlines(), 1):
        line = raw.split(";", 1)[0].split("#", 1)[0].strip()
        if not line:
            continue
        if ":" in line:
            label, remainder = line.split(":", 1)
            label = label.strip()
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", label):
                raise ValueError(f"line {line_no}: invalid label {label!r}")
            if label in labels:
                raise ValueError(f"line {line_no}: duplicate label {label}")
            labels[label] = pc
            line = remainder.strip()
            if not line:
                continue
        pieces = line.split(None, 1)
        mnemonic = pieces[0].upper()
        args = split_args(pieces[1]) if len(pieces) > 1 else []
        if mnemonic not in OPS:
            raise ValueError(f"line {line_no}: unknown instruction {mnemonic}")
        statements.append((line_no, mnemonic, args))
        pc += 1
    if pc > 64:
        raise ValueError(f"program has {pc} instructions; maximum is 64")
    return labels, statements


def assemble_instruction(line_no: int, mnemonic: str, args: list[str], labels: dict[str, int]) -> int:
    op = OPS[mnemonic]
    def need(n):
        if len(args) != n:
            raise ValueError(f"line {line_no}: {mnemonic} expects {n} argument(s), got {len(args)}")
    if mnemonic in ("NOP", "HALT"):
        need(0); return op << 12
    if mnemonic == "LDI":
        need(2); r, imm = reg(args[0]), number(args[1])
        if not 0 <= imm <= 255: raise ValueError(f"line {line_no}: immediate must be 0..255")
        return (op << 12) | (r << 10) | imm
    if mnemonic in ("OUT", "DIR", "SHL", "SHR", "DEC", "OUTIO"):
        need(1); return (op << 12) | (reg(args[0]) << 10)
    if mnemonic == "IN":
        need(2); r = reg(args[0]); bus, idx = pin(args[1])
        if bus == 2: raise ValueError(f"line {line_no}: IN accepts UIx or IOx pins")
        if idx != 0: raise ValueError(f"line {line_no}: IN reads the complete 8-bit UI or IO bank; use UI0/IO0")
        return (op << 12) | (r << 10) | bus
    if mnemonic == "WAIT":
        need(1); cycles = number(args[0])
        if not 0 <= cycles <= 4095: raise ValueError(f"line {line_no}: WAIT range is 0..4095")
        return (op << 12) | cycles
    if mnemonic == "JMP":
        need(1); target = labels[args[0]] if args[0] in labels else number(args[0])
        if not 0 <= target < 64: raise ValueError(f"line {line_no}: jump target must be 0..63")
        return (op << 12) | target
    if mnemonic == "JNZ":
        need(2); r = reg(args[0]); target = labels[args[1]] if args[1] in labels else number(args[1])
        if not 0 <= target < 64: raise ValueError(f"line {line_no}: jump target must be 0..63")
        return (op << 12) | (r << 10) | target
    if mnemonic == "OUTBIT":
        need(2); r = reg(args[0]); bus, idx = pin(args[1])
        if bus != 2: raise ValueError(f"line {line_no}: OUTBIT accepts UOx output pins")
        return (op << 12) | (r << 10) | (idx << 7)
    if mnemonic == "INSHIFT":
        if len(args) not in (2, 3):
            raise ValueError(f"line {line_no}: INSHIFT expects 2 or 3 arguments")
        r = reg(args[0]); bus, idx = pin(args[1])
        if bus == 2: raise ValueError(f"line {line_no}: INSHIFT accepts UIx or IOx pins")
        direction = 0
        if len(args) == 3:
            direction_name = args[2].upper()
            if direction_name not in ("LEFT", "RIGHT"):
                raise ValueError(f"line {line_no}: INSHIFT direction must be LEFT or RIGHT")
            direction = 1 if direction_name == "RIGHT" else 0
        return (op << 12) | (r << 10) | (bus << 9) | (idx << 6) | (direction << 5)
    if mnemonic == "WAITPIN":
        need(2); bus, idx = pin(args[0]); level = number(args[1])
        if bus == 2: raise ValueError(f"line {line_no}: WAITPIN accepts UIx or IOx pins")
        if level not in (0, 1): raise ValueError(f"line {line_no}: WAITPIN level must be 0 or 1")
        return (op << 12) | (bus << 9) | (idx << 6) | (level << 5)
    raise AssertionError(mnemonic)


def assemble(text: str) -> list[int]:
    labels, statements = parse_source(text)
    return [assemble_instruction(line, mnemonic, args, labels)
            for line, mnemonic, args in statements]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    args = parser.parse_args()
    words = assemble(args.source.read_text())
    output = "\n".join(f"{word:04X}" for word in words) + "\n"
    if args.output:
        args.output.write_text(output)
    else:
        print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
